"""Prediksi harian Model B · peluang ada laporan banjir besok untuk 8 kota → tabel `flood_predictions`.

Fitur dihitung dengan `model_b.city_frame` + `model_b.add_derived`, kode yang sama dengan
pelatihan (notebook 05). Sumbernya disesuaikan dengan yang tersedia pagi ini (hari D, target T = D+1):

| fitur | pelatihan | di sini |
|---|---|---|
| hujan T dan T−1 | ERA5 | run best_match terbaru (sama dengan uji realistis notebook 05) |
| hujan teramati s.d. T−2 | ERA5 | ERA5 dari `obs_daily`; hari yang belum ada di ERA5 (±5 hari terakhir) diisi run best_match hari itu |
| kelembapan tanah T−6 | ERA5-Land | ditarik langsung dari ERA5-Land; kalau T−6 belum tersedia, nilai terakhir maks. 4 hari sebelumnya |
| debit T−1 dan T | GloFAS reanalisis | `river_daily` (riwayat + prakiraan GloFAS) |

Klimatologi persentil dihitung ulang dari `obs_daily` dan `river_daily` sampai `model_b.DEV_END`,
data yang sama dengan pelatihan. Model dimuat lewat alias `siaganusa-banjir@champion`, dengan
salinan di `models/` kalau MLflow tidak terjangkau (sama seperti Model A).

Kota yang fiturnya belum lengkap dilewati dan dicatat, bukan ditebak.
"""

import json
import logging
from datetime import UTC, date, datetime, timedelta

import pandas as pd
from sqlalchemy import text

from pipeline import model_b as mb
from pipeline.ingest import previous_runs, soil_moisture
from pipeline.locations import PILOT_LOCATIONS
from pipeline.transform import previous_runs as previous_runs_tf
from pipeline.transform import soil_moisture as soil_moisture_tf

log = logging.getLogger(__name__)

HISTORY_DAYS = 60       # cukup untuk hujan 30 hari + pergeseran T−2 dan sela ERA5
SOIL_DAYS = 14
SOIL_FFILL_DAYS = 4     # ERA5-Land kadang tertinggal lebih dari 5 hari


def load_db(engine) -> dict[str, pd.DataFrame]:
    """ERA5 harian dan debit GloFAS dari database (seluruh riwayat: dipakai juga untuk klimatologi)."""
    with engine.connect() as conn:
        rain = pd.read_sql(text("SELECT location, date, precip_mm::float AS precip_mm FROM obs_daily "
                                "WHERE dataset = 'era5' AND precip_mm IS NOT NULL"), conn, parse_dates=["date"])
        river = pd.read_sql(text("SELECT p.location, r.date, r.discharge_m3s::float AS discharge_m3s "
                                 "FROM river_daily r JOIN river_points p ON p.slug = r.point"), conn, parse_dates=["date"])
    return {"rain": rain, "river": river}


def live_rain(session, today: date) -> pd.DataFrame:
    """Hujan harian run best_match terbaru, `HISTORY_DAYS` hari terakhir sampai besok → (location, date, precip_mm)."""
    items = previous_runs.fetch(session, PILOT_LOCATIONS, mb.FORECAST_MODEL, today - timedelta(days=HISTORY_DAYS),
                                today + timedelta(days=1), hourly=("precipitation",))
    df = previous_runs_tf.daily_frame(items, PILOT_LOCATIONS, mb.FORECAST_MODEL, label="live best_match")
    df = df.rename(columns={"precip_d0_mm": "precip_mm"})[["location", "date", "precip_mm"]].dropna()
    df["date"] = pd.to_datetime(df["date"])
    return df


def live_soil(session, today: date) -> pd.DataFrame:
    items = soil_moisture.fetch_year(session, PILOT_LOCATIONS, today - timedelta(days=SOIL_DAYS), today - timedelta(days=1))
    df = soil_moisture_tf.daily_frame(items, PILOT_LOCATIONS, label="live era5_land")
    df["date"] = pd.to_datetime(df["date"])
    return df


def features_for(target: pd.Timestamp, era5: pd.DataFrame, live: pd.DataFrame, soil: pd.DataFrame,
                 river: pd.DataFrame, refs: dict) -> pd.DataFrame:
    """Satu baris fitur per kota untuk tanggal `target`. ERA5 diutamakan; hari tanpa ERA5 diisi run best_match.

    Hujan hari target dan sehari sebelumnya **selalu** dari run best_match (prakiraan), walau ERA5 sudah
    ada (mis. saat menghitung ulang tanggal lampau), supaya sama dengan kondisi produksi.
    """
    start = target - pd.Timedelta(days=HISTORY_DAYS)
    cal = pd.date_range(start, target, freq="D")
    frames = []
    for loc in PILOT_LOCATIONS:
        def series(df, col, slug=loc.slug):
            s = df[df["location"] == slug].set_index("date")[col].sort_index()
            return s[~s.index.duplicated(keep="last")]
        rain = series(era5, "precip_mm").reindex(cal)
        fc = series(live, "precip_mm").reindex(cal)
        rain = rain.where(rain.index < target - pd.Timedelta(days=1), fc).combine_first(fc)
        sm = soil[soil["location"] == loc.slug].set_index("date").sort_index()
        sm = sm[mb.SOIL_FEATURES].reindex(cal).ffill(limit=SOIL_FFILL_DAYS)
        q = series(river, "discharge_m3s").reindex(cal)
        frames.append(mb.city_frame(loc.slug, rain, sm, q))
    df = pd.concat(frames, ignore_index=True)
    return mb.add_derived(df[df["date"] == target].reset_index(drop=True), refs)


def predict(session, engine, today: date) -> tuple[pd.DataFrame, list[str]]:
    """Kembalikan (baris `flood_predictions`, kota yang dilewati karena fiturnya belum lengkap)."""
    from pipeline.config import settings
    from pipeline.predict import load_champion

    target = pd.Timestamp(today + timedelta(days=1))
    db = load_db(engine)
    refs = mb.fit_refs(db)
    rows = features_for(target, db["rain"], live_rain(session, today), live_soil(session, today), db["river"], refs)
    complete = rows[mb.FEATURES].notna().all(axis=1)
    skipped = rows.loc[~complete, "location"].tolist()
    rows = rows[complete].reset_index(drop=True)
    if rows.empty:
        raise RuntimeError(f"fitur Model B untuk {target.date()} belum lengkap di semua kota")

    cache_root = settings.data_dir / "models" / mb.MODEL_NAME
    cache_root.mkdir(parents=True, exist_ok=True)
    model, version, _ = load_champion(cache_root, mb.MODEL_NAME)
    prob = model.predict_proba(rows[mb.FEATURES])[:, 1]
    levels = [mb.prob_level(p) for p in prob]
    out = pd.DataFrame({
        "location": rows["location"],
        "target_date": target.date(),
        "model_name": mb.MODEL_NAME,
        "model_version": version,
        "issued_at": datetime.now(UTC),
        "prob": prob.round(4),
        "level": levels,
        "warning": [lv == mb.WARNING_LEVEL for lv in levels],
        # Alasan hanya untuk peluang yang memang naik (Sedang/Tinggi). Di level Rendah, "hujan beberapa hari
        # terakhir tinggi" (dibanding rata-rata setahun) akan menyesatkan saat musim hujan.
        "drivers": [json.dumps(d if lv != "Rendah" else [], ensure_ascii=False)
                    for d, lv in zip(mb.drivers(model, rows), levels, strict=True)],
    })
    return out, skipped
