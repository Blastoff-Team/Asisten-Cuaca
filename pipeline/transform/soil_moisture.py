"""Kelembapan tanah ERA5-Land per jam → rata-rata harian per (kota, tanggal WIB)."""

import json
from pathlib import Path

import pandas as pd

from pipeline.ingest.soil_moisture import FILE_PREFIX
from pipeline.locations import Location

# kolom harian → variabel per jam
COLUMNS = {
    "sm_0_7cm": "soil_moisture_0_to_7cm",
    "sm_7_28cm": "soil_moisture_7_to_28cm",
    "sm_28_100cm": "soil_moisture_28_to_100cm",
}
MIN_HOURS = 18  # rata-rata harian hanya sah kalau ≥18 dari 24 jam ada
MAX_SHIFT_DEG = 0.5  # grid ±9 km; >0,5° berarti urutan lokasi tertukar


def daily_frame(items: list[dict], locations: tuple[Location, ...], label: str = "api") -> pd.DataFrame:
    if len(items) != len(locations):
        raise ValueError(f"{label}: {len(items)} lokasi, diharapkan {len(locations)}")
    frames = []
    for loc, item in zip(locations, items, strict=True):
        if abs(item["latitude"] - loc.lat) > MAX_SHIFT_DEG or abs(item["longitude"] - loc.lon) > MAX_SHIFT_DEG:
            raise ValueError(f"{label}: koordinat {item['latitude']},{item['longitude']} bukan {loc.slug}")
        hourly = pd.DataFrame(item["hourly"])
        day = pd.to_datetime(hourly["time"]).dt.date
        out = pd.DataFrame(index=sorted(day.unique()))
        for col, var in COLUMNS.items():
            if var not in hourly:
                out[col] = float("nan")
                continue
            values = pd.to_numeric(hourly[var], errors="coerce")
            mean = values.groupby(day).mean()
            n = values.notna().groupby(day).sum()
            out[col] = mean.where(n >= MIN_HOURS)
        out = out.rename_axis("date").reset_index()
        out.insert(0, "location", loc.slug)
        frames.append(out)
    df = pd.concat(frames, ignore_index=True)
    return df.dropna(subset=list(COLUMNS), how="all").reset_index(drop=True)


def files_frame(directory: Path, locations: tuple[Location, ...]) -> pd.DataFrame:
    frames = [
        daily_frame(json.loads(p.read_text(encoding="utf-8")), locations, label=p.name)
        for p in sorted(Path(directory).glob(f"{FILE_PREFIX}*.json"))
    ]
    if not frames:
        return pd.DataFrame(columns=["location", "date", *COLUMNS])
    return pd.concat(frames, ignore_index=True).drop_duplicates(["location", "date"], keep="last")
