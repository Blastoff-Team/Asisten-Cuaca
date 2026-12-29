"""Label Model B: laporan banjir PetaBencana per (kota, tanggal WIB) untuk 8 kota pilot.

Indeks risiko v1 hanya punya label untuk Jakarta (laporan Jabodetabek). Arsip yang sama
ternyata juga memuat laporan di kota pilot lain, jadi label diperluas ke semua kota:

- Wilayah kota = laporan dalam radius `CITY_RADIUS_KM` dari titik kota. `region_code` baru
  terisi sejak 2023, jadi koordinat dipakai untuk semua tahun supaya definisinya sama.
  Radius 20 km tidak saling tumpang tindih (jarak terdekat, Jakarta–Bogor, ±51 km).
- Penanda latihan/uji dan ledakan laporan (`clean_floods`) dihitung **per kota**, supaya
  laporan di kota lain tidak ikut menaikkan hitungan sel-jam.
- Hari tanpa laporan diisi 0 untuk seluruh rentang arsip, karena "tidak ada laporan" juga
  label. Tanggal memakai WIB untuk semua kota (Makassar juga), sama seperti arsip ERA5.
- `n_cells` = jumlah sel ±5 km yang berlaporan. Ukuran luas genangan ini lebih tahan
  terhadap perbedaan jumlah pengguna antarkota daripada jumlah laporan mentah.

Batasan: jumlah pengguna PetaBencana berbeda antarkota dan antartahun, jadi "tidak ada
laporan" bukan bukti tidak ada banjir, terutama di kota dengan sedikit pengguna.
"""

import pandas as pd

from pipeline.clean.petabencana import clean_floods, within_km
from pipeline.locations import Location

CITY_RADIUS_KM = 20.0
COLUMNS = ["location", "date", "n_reports", "n_cells", "n_excluded", "max_depth_cm"]


def city_daily(raw: pd.DataFrame, locations: tuple[Location, ...], radius_km: float = CITY_RADIUS_KM,
               start=None, end=None) -> pd.DataFrame:
    """`raw` dari `load_archive`. Kembalikan satu baris per (kota, tanggal), termasuk hari tanpa laporan."""
    raw = raw[raw["lon"].notna() & raw["lat"].notna()]
    dates = raw["created_at_wib"].dt.date
    start = start or dates.min()
    end = end or dates.max()
    calendar = pd.Index(pd.date_range(start, end, freq="D").date, name="date")

    frames = []
    for loc in locations:
        floods = clean_floods(raw, region=within_km(raw, loc.lat, loc.lon, radius_km))
        kept = floods[~floods["is_excluded"]]
        depth = pd.to_numeric(kept["flood_depth"], errors="coerce").where(lambda s: s.between(0, 500))
        daily = pd.DataFrame({
            "n_reports": kept.groupby("date").size(),
            "n_cells": kept.groupby("date")["cell"].nunique(),
            "n_excluded": floods[floods["is_excluded"]].groupby("date").size(),
            "max_depth_cm": depth.groupby(kept["date"]).max(),
        }).reindex(calendar)
        for col in ("n_reports", "n_cells", "n_excluded"):
            daily[col] = daily[col].fillna(0).astype(int)
        frames.append(daily.reset_index().assign(location=loc.slug))
    return pd.concat(frames, ignore_index=True)[COLUMNS]
