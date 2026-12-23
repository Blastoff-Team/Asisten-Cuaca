"""File CHIRPS ClimateSERV → satu baris per (kota, tanggal): `chirps_mean_mm`, `chirps_max_mm`."""

import json
from datetime import datetime
from pathlib import Path

import pandas as pd

COLUMNS = ("chirps_mean_mm", "chirps_max_mm")


def rows_frame(record: dict) -> pd.DataFrame:
    """Nilai negatif (penanda kosong ClimateSERV, mis. -9999) menjadi NaN, bukan 0."""
    rows = [{"date": datetime.strptime(r["date"], "%m/%d/%Y").date(), "value": r.get("raw_value")}
            for r in record["data"]]
    df = pd.DataFrame(rows, columns=["date", "value"])
    df["value"] = pd.to_numeric(df["value"], errors="coerce")
    df.loc[df["value"] < 0, "value"] = float("nan")
    return df


def files_frame(directory: Path) -> pd.DataFrame:
    parts = {}
    for path in sorted(Path(directory).glob("*_*.json")):
        record = json.loads(path.read_text(encoding="utf-8"))
        df = rows_frame(record).set_index("date")["value"].rename(f"chirps_{record['op']}_mm")
        parts.setdefault(record["location"], []).append(df)
    frames = [pd.concat(series, axis=1).rename_axis("date").reset_index().assign(location=loc)
              for loc, series in parts.items()]
    if not frames:
        return pd.DataFrame(columns=["location", "date", *COLUMNS])
    out = pd.concat(frames, ignore_index=True)
    for col in COLUMNS:
        if col not in out:
            out[col] = float("nan")
    return out[["location", "date", *COLUMNS]].sort_values(["location", "date"]).reset_index(drop=True)
