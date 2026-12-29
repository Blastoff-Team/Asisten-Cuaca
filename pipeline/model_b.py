"""Model B · peluang banjir **besok** per kota (machine learning), dipakai notebook 05.

Satu baris = satu kota pada tanggal target T (hari yang diprediksi). Prediksi dibuat pagi
hari sebelumnya (T−1), jadi fitur hanya memakai informasi yang ada saat itu:

| fitur | isi | di pelatihan | di produksi / uji realistis |
|---|---|---|---|
| `rain_t`, `rain_t1` | hujan hari T dan T−1 | ERA5 (proksi prakiraan sempurna) | prakiraan best_match (Previous Runs) |
| `rain_obs_*`, `api_obs` | hujan yang sudah lewat, berakhir T−2 | ERA5 | estimasi dari run prakiraan (ERA5 tertinggal ±5 hari) |
| `sm_*` | kelembapan tanah ERA5-Land | nilai T−6 | nilai terakhir yang tersedia (tertinggal ±5 hari) |
| `q_*` | debit GloFAS T−1 dan T | reanalisis | prakiraan GloFAS |

Label (laporan PetaBencana, radius 20 km, lihat `pipeline.transform.flood_labels`):
- `y_any`: ada ≥1 laporan banjir di kota itu pada hari T (target pelatihan)
- `y_big`: laporan dari ≥3 sel ±5 km (banjir meluas), dan `y_20`: ≥20 laporan (pembanding notebook 03)

Persentil dihitung terhadap klimatologi dari periode **pengembangan saja** (`ClimateRef`),
supaya data uji tidak bocor ke fitur.
"""

from dataclasses import dataclass
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from pipeline.clean.petabencana import load_archive
from pipeline.locations import PILOT_LOCATIONS
from pipeline.rainfall import bmkg_category
from pipeline.risk import FORECAST_SCORE, flood_freq_score, risk_index, tail_score
from pipeline.rivers import RIVER_POINTS
from pipeline.transform import chirps as chirps_tf
from pipeline.transform import flood_labels, previous_runs, soil_moisture
from pipeline.transform.forecast import era5_frame
from pipeline.transform.rivers import glofas_files_frame

CITIES = tuple(loc.slug for loc in PILOT_LOCATIONS)
START = pd.Timestamp("2017-01-01")
DEV_END = pd.Timestamp("2025-06-30")      # pengembangan: LOSO per tahun hidrologi Jul–Jun
TEST_START = pd.Timestamp("2025-07-01")   # uji: dibuka sekali di akhir
SOIL_LAG_DAYS = 6
API_K = 0.85  # indeks hujan anteseden: hujan i hari lalu berbobot 0,85^i (30 hari)
BIG_CELLS = 3
FORECAST_MODEL = "best_match"
# Riwayat banjir indeks risiko v1 (v_flood_season_freq, dasar-angka §3). Kota lain tidak punya → bobot dibagi ulang.
FLOOD_FREQ_V1 = {"jakarta": 0.25, "bogor": 0.01}

RAIN_FEATURES = ["rain_t", "rain_t1", "rain_t_pct", "rain_obs_3d", "rain_obs_7d", "rain_obs_14d", "rain_obs_30d",
                 "api_obs", "rain_obs_7d_pct"]
SOIL_FEATURES = ["sm_0_7cm", "sm_7_28cm", "sm_28_100cm"]
RIVER_FEATURES = ["q_t_pct", "q_t1_pct", "q_rise"]
SEASON_FEATURES = ["month_sin", "month_cos"]
CITY_FEATURES = [f"city_{c}" for c in CITIES]
FEATURES = RAIN_FEATURES + SOIL_FEATURES + RIVER_FEATURES + SEASON_FEATURES + CITY_FEATURES
# +1: nilai lebih besar tidak boleh menurunkan peluang banjir. 0: bebas (musim, kota).
MONOTONIC = [1 if f in RAIN_FEATURES + SOIL_FEATURES + RIVER_FEATURES else 0 for f in FEATURES]
CHIRPS_FEATURES = ["chirps_t", "chirps_t1", "chirps_max_t"]


def hydro_year(dates: pd.Series) -> pd.Series:
    """Tahun hidrologi Jul–Jun, dilabeli tahun Juli-nya (Jul 2019–Jun 2020 → 2019). Satu musim hujan utuh per fold."""
    return (pd.to_datetime(dates) - pd.DateOffset(months=6)).dt.year


# ---------------------------------------------------------------------------
# Sumber
# ---------------------------------------------------------------------------
def load_sources(raw_dir: Path) -> dict[str, pd.DataFrame]:
    """Baca semua file mentah → tabel harian (kolom `date` bertipe datetime64)."""
    raw_dir = Path(raw_dir)
    om = raw_dir / "open-meteo"
    era5_paths = sorted(p for p in om.glob("archive_daily_era5_*.json") if "era5_land" not in p.name)
    rain = (pd.concat([era5_frame(p, PILOT_LOCATIONS, "era5") for p in era5_paths], ignore_index=True)
            .drop_duplicates(["location", "date"], keep="last")[["location", "date", "precip_mm"]])

    river, _ = glofas_files_frame(sorted((raw_dir / "glofas").glob("daily_*.json")), RIVER_POINTS, date.today())
    point_city = {p.slug: p.location for p in RIVER_POINTS}
    river = river.assign(location=river["point"].map(point_city))[["location", "date", "discharge_m3s"]]

    fc = previous_runs.files_frame(sorted(om.glob(f"previous_runs_{FORECAST_MODEL}_*.json")), PILOT_LOCATIONS)
    fc = fc[["location", "date", "precip_d0_mm", "precip_d1_mm"]]

    labels = flood_labels.city_daily(load_archive(raw_dir / "petabencana"), PILOT_LOCATIONS, start=START.date())
    out = {
        "rain": rain,
        "soil": soil_moisture.files_frame(om, PILOT_LOCATIONS),
        "river": river,
        "forecast": fc,
        "labels": labels,
        "chirps": chirps_tf.files_frame(raw_dir / "chirps"),
    }
    for df in out.values():
        df["date"] = pd.to_datetime(df["date"])
    return out


# ---------------------------------------------------------------------------
# Klimatologi untuk persentil (dari periode pengembangan saja)
# ---------------------------------------------------------------------------
@dataclass
class ClimateRef:
    """Nilai acuan terurut per (kota, bulan). Persentil mid-rank sama seperti `pipeline.risk.percentile`."""
    values: dict[tuple[str, int], np.ndarray]

    @classmethod
    def fit(cls, df: pd.DataFrame, col: str) -> "ClimateRef":
        d = df.dropna(subset=[col])
        return cls({(c, int(m)): np.sort(g[col].to_numpy())
                    for (c, m), g in d.groupby([d["location"], d["date"].dt.month])})

    def percentile(self, cities: pd.Series, dates: pd.Series, values: pd.Series) -> np.ndarray:
        out = np.full(len(values), np.nan)
        months = pd.to_datetime(dates).dt.month.to_numpy()
        cities, values = np.asarray(cities), np.asarray(values, dtype=float)
        for (c, m), ref in self.values.items():
            idx = np.flatnonzero((cities == c) & (months == m) & ~np.isnan(values))
            if len(idx) == 0 or len(ref) == 0:
                continue
            lo = np.searchsorted(ref, values[idx], side="left")
            hi = np.searchsorted(ref, values[idx], side="right")
            out[idx] = (lo + 0.5 * (hi - lo)) / len(ref)
        return out


def fit_refs(src: dict[str, pd.DataFrame], dev_end: pd.Timestamp = DEV_END) -> dict[str, ClimateRef]:
    rain = src["rain"][src["rain"]["date"] <= dev_end].sort_values(["location", "date"]).copy()
    by_city = rain.groupby("location")["precip_mm"]
    rain["obs_7d"] = by_city.transform(lambda s: s.rolling(7, min_periods=7).sum())
    rain["sum_3d"] = by_city.transform(lambda s: s.rolling(3, min_periods=3).sum())
    river = src["river"][src["river"]["date"] <= dev_end]
    return {
        "rain_1d": ClimateRef.fit(rain, "precip_mm"),
        "rain_7d": ClimateRef.fit(rain, "obs_7d"),
        "rain_3d": ClimateRef.fit(rain, "sum_3d"),
        "river": ClimateRef.fit(river, "discharge_m3s"),
    }


# ---------------------------------------------------------------------------
# Fitur
# ---------------------------------------------------------------------------
def _api(obs: pd.Series, k: float = API_K, days: int = 30) -> pd.Series:
    weights = k ** np.arange(days - 1, -1, -1)  # terlama → terbaru
    return obs.rolling(days, min_periods=days).apply(lambda x: float(np.dot(x, weights)), raw=True)


def city_frame(city: str, rain: pd.Series, soil: pd.DataFrame, river: pd.Series,
               chirps: pd.DataFrame | None = None) -> pd.DataFrame:
    """Fitur mentah satu kota; indeks = tanggal target T (kalender harian penuh)."""
    start = min(s.index.min() for s in (rain, river) if len(s))
    end = max(rain.index.max(), river.index.max())
    cal = pd.date_range(start, end, freq="D")
    r = rain.reindex(cal)
    q = river.reindex(cal)
    f = pd.DataFrame(index=cal)
    f["rain_t"] = r
    f["rain_t1"] = r.shift(1)
    obs = r.shift(2)  # hujan yang sudah lewat saat prediksi dibuat (berakhir T−2)
    for n in (3, 7, 14, 30):
        f[f"rain_obs_{n}d"] = obs.rolling(n, min_periods=n).sum()
    f["api_obs"] = _api(obs)
    f["rain_obs_2d"] = obs.rolling(2, min_periods=2).sum()  # T−2 + T−3, untuk risk-v1 versi prakiraan asli
    f["rain_72h_v1"] = f["rain_t1"] + f["rain_obs_2d"]  # untuk pembanding risk-v1
    sm = soil.reindex(cal)
    for col in SOIL_FEATURES:
        f[col] = sm[col].shift(SOIL_LAG_DAYS) if col in sm else np.nan
    f["q_t"] = q
    f["q_t1"] = q.shift(1)
    f["q_rise"] = np.log1p(q) - np.log1p(q.shift(3))
    if chirps is not None and len(chirps):
        c = chirps.reindex(cal)
        f["chirps_t"] = c["chirps_mean_mm"]
        f["chirps_t1"] = c["chirps_mean_mm"].shift(1)
        f["chirps_max_t"] = c["chirps_max_mm"]
    else:
        f[CHIRPS_FEATURES] = np.nan
    return f.rename_axis("date").reset_index().assign(location=city)


def add_derived(df: pd.DataFrame, refs: dict[str, ClimateRef]) -> pd.DataFrame:
    """Persentil, musim, kota. Dipanggil ulang setelah `rain_t`/`rain_t1` diganti prakiraan asli."""
    df = df.copy()
    loc, d = df["location"], df["date"]
    df["rain_t_pct"] = refs["rain_1d"].percentile(loc, d, df["rain_t"])
    df["rain_obs_7d_pct"] = refs["rain_7d"].percentile(loc, d, df["rain_obs_7d"])
    df["q_t_pct"] = refs["river"].percentile(loc, d, df["q_t"])
    df["q_t1_pct"] = refs["river"].percentile(loc, d, df["q_t1"])
    month = d.dt.month
    df["month_sin"] = np.sin(2 * np.pi * month / 12)
    df["month_cos"] = np.cos(2 * np.pi * month / 12)
    for c in CITIES:
        df[f"city_{c}"] = (loc == c).astype(int)
    df["risk_v1"] = risk_v1_score(df, refs)
    return df


def risk_v1_score(df: pd.DataFrame, refs: dict[str, ClimateRef]) -> np.ndarray:
    """Indeks risiko v1 (0–100) dengan informasi yang sama seperti model: hujan 72 jam s.d. T−1,
    prakiraan = hujan hari T, debit = maks(T−1, T), riwayat banjir seperti di produksi."""
    rain_p = refs["rain_3d"].percentile(df["location"], df["date"], df["rain_72h_v1"])
    q_max = df[["q_t", "q_t1"]].max(axis=1, skipna=False)
    river_p = refs["river"].percentile(df["location"], df["date"], q_max)
    scores = []
    for city, rp, mm, qp in zip(df["location"], rain_p, df["rain_t"], river_p, strict=True):
        comp = {
            "rain_72h": tail_score(None if np.isnan(rp) else rp),
            "forecast": None if pd.isna(mm) else FORECAST_SCORE[bmkg_category(mm) or "tidak hujan"],
            "river": tail_score(None if np.isnan(qp) else qp),
            "flood_freq": flood_freq_score(FLOOD_FREQ_V1.get(city)),
        }
        s = risk_index(comp)["score"]
        scores.append(np.nan if s is None else s)
    return np.array(scores, dtype=float)


def build_dataset(src: dict[str, pd.DataFrame], refs: dict[str, ClimateRef]) -> pd.DataFrame:
    """Gabungkan fitur + label untuk semua kota. Baris tanpa label atau tanpa fitur hujan dibuang."""
    frames = []
    for city in CITIES:
        def series(name, col, city=city):
            t = src[name]
            return t[t["location"] == city].set_index("date")[col].sort_index()
        soil = src["soil"][src["soil"]["location"] == city].set_index("date").sort_index()
        chirps = src["chirps"][src["chirps"]["location"] == city].set_index("date").sort_index()
        frames.append(city_frame(city, series("rain", "precip_mm"), soil, series("river", "discharge_m3s"), chirps))
    df = pd.concat(frames, ignore_index=True)
    labels = src["labels"][["location", "date", "n_reports", "n_cells"]]
    df = df.merge(labels, on=["location", "date"], how="inner")
    df = df[(df["date"] >= START) & df["rain_t"].notna() & df["rain_obs_30d"].notna()].reset_index(drop=True)
    df["y_any"] = (df["n_reports"] >= 1).astype(int)
    df["y_big"] = (df["n_cells"] >= BIG_CELLS).astype(int)
    df["y_20"] = (df["n_reports"] >= 20).astype(int)
    df["hydro_year"] = hydro_year(df["date"])
    return add_derived(df, refs)


def with_real_forecast(df: pd.DataFrame, forecast: pd.DataFrame, refs: dict[str, ClimateRef]) -> pd.DataFrame:
    """Ganti hujan T dan T−1 dengan prakiraan yang benar-benar terbit pagi T−1 (uji realistis).

    - `rain_t`  ← prakiraan untuk T yang terbit sehari sebelumnya (`precip_d1_mm` tanggal T)
    - `rain_t1` ← run hari T−1 sendiri untuk T−1 (`precip_d0_mm` tanggal T−1)
    Baris tanpa prakiraan dibuang.
    """
    fc = forecast.set_index(["location", "date"])
    key_t = pd.MultiIndex.from_arrays([df["location"], df["date"]])
    key_t1 = pd.MultiIndex.from_arrays([df["location"], df["date"] - pd.Timedelta(days=1)])
    out = df.copy()
    out["rain_t"] = fc["precip_d1_mm"].reindex(key_t).to_numpy()
    out["rain_t1"] = fc["precip_d0_mm"].reindex(key_t1).to_numpy()
    out["rain_72h_v1"] = out["rain_t1"] + out["rain_obs_2d"]
    out = out.dropna(subset=["rain_t", "rain_t1"]).reset_index(drop=True)
    return add_derived(out, refs)



# ---------------------------------------------------------------------------
# Produksi: level, peringatan, alasan
# ---------------------------------------------------------------------------
MODEL_NAME = "siaganusa-banjir"
# Ambang dari notebook 05 (tag versi model v1): Tinggi = presisi 60% di data pengembangan, Sedang = F1 tertinggi.
PROB_LEVELS = ((0.6118, "Tinggi"), (0.1906, "Sedang"), (0.0, "Rendah"))
WARNING_LEVEL = "Tinggi"  # hanya level ini yang menyalakan peringatan di web (#47)

# Kelompok fitur cuaca → kalimat awam untuk `drivers`. Kota dan musim tidak pernah dijadikan alasan.
DRIVER_GROUPS = {
    "prakiraan hujan besok tinggi": ["rain_t", "rain_t_pct"],
    "hujan hari ini": ["rain_t1"],
    "hujan beberapa hari terakhir tinggi": ["rain_obs_3d", "rain_obs_7d", "rain_obs_14d", "rain_obs_30d", "api_obs",
                                            "rain_obs_7d_pct"],
    "tanah sudah basah": SOIL_FEATURES,
    "debit sungai di atas biasanya": RIVER_FEATURES,
}
DRIVER_MIN_LOGIT = 0.25  # kontribusi minimal (skala log-odds) supaya disebut sebagai alasan


def prob_level(p: float) -> str:
    return next(name for threshold, name in PROB_LEVELS if p >= threshold)


def drivers(model, X: pd.DataFrame) -> list[list[str]]:
    """Alasan peluang naik per baris, dari kontribusi tiap kelompok fitur cuaca.

    Hanya untuk pipeline StandardScaler + LogisticRegression (model v1): kontribusi = koefisien ×
    nilai terstandar. Model jenis lain → daftar kosong (alasan tidak ditebak).
    """
    steps = getattr(model, "named_steps", {})
    scaler, logreg = steps.get("standardscaler"), steps.get("logisticregression")
    if scaler is None or logreg is None:
        return [[] for _ in range(len(X))]
    z = (X[FEATURES].to_numpy(dtype=float) - scaler.mean_) / scaler.scale_
    contrib = pd.DataFrame(z * logreg.coef_[0], columns=FEATURES, index=X.index)
    out = []
    for _, row in contrib.iterrows():
        sums = {label: float(row[cols].sum()) for label, cols in DRIVER_GROUPS.items()}
        out.append([label for label, v in sorted(sums.items(), key=lambda kv: -kv[1]) if v >= DRIVER_MIN_LOGIT])
    return out
