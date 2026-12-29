"""Data tambahan Model B: label banjir 8 kota, kelembapan tanah ERA5-Land, CHIRPS."""

import json
from datetime import date

import numpy as np
import pandas as pd
import pytest

from pipeline.clean import petabencana as pb
from pipeline.ingest import chirps as chirps_ingest
from pipeline.locations import Location
from pipeline.transform import chirps, flood_labels, soil_moisture

JKT = Location("jakarta", "Jakarta (Kemayoran)", "31.71.03.1001", -6.1647, 106.8454)
BDG = Location("bandung", "Bandung (Sukarasa)", "32.73.01.1001", -6.8742, 107.5854)


def _reports(rows):
    df = pd.DataFrame(rows, columns=["pkey", "created_at", "lon", "lat", "text", "has_image"])
    df["created_at"] = pd.to_datetime(df["created_at"], utc=True)
    df["created_at_wib"] = df["created_at"].dt.tz_convert("Asia/Jakarta")
    return df.assign(disaster_type="flood", partner_code=None, region_code=None, flood_depth=40)


def test_within_km_uses_distance_and_rejects_missing_coords():
    df = pd.DataFrame({"lat": [-6.1647, -6.30, -6.62, None], "lon": [106.8454, 106.8454, 106.81, None]})
    # 0 km, ±15 km, ±51 km (Bogor), tanpa koordinat
    assert pb.within_km(df, JKT.lat, JKT.lon, 20).tolist() == [True, True, False, False]


def test_city_daily_fills_zero_days_and_drops_drills():
    raw = _reports([
        (1, "2024-01-01T03:00:00Z", 106.85, -6.17, "banjir 40 cm", True),
        (2, "2024-01-01T04:00:00Z", 106.95, -6.17, "air masuk rumah", True),  # sel lain
        (3, "2024-01-01T05:00:00Z", 106.85, -6.17, "simulasi HKB", True),      # latihan
        (4, "2024-01-03T03:00:00Z", 107.59, -6.88, "banjir", True),            # Bandung
    ])
    out = flood_labels.city_daily(raw, (JKT, BDG)).set_index(["location", "date"])
    jkt = out.loc["jakarta"]
    assert list(jkt.index) == [date(2024, 1, 1), date(2024, 1, 2), date(2024, 1, 3)]
    assert jkt.loc[date(2024, 1, 1), ["n_reports", "n_cells", "n_excluded"]].tolist() == [2, 2, 1]
    assert jkt.loc[date(2024, 1, 2), "n_reports"] == 0
    assert out.loc[("bandung", date(2024, 1, 3)), "n_reports"] == 1
    assert out.loc[("bandung", date(2024, 1, 1)), "n_reports"] == 0


def test_city_daily_counts_bursts_per_city():
    # 12 laporan tanpa foto di satu sel-jam Jakarta = ledakan; laporan Bandung tidak terpengaruh
    rows = [(i, "2024-02-01T03:10:00Z", 106.85, -6.17, "banjir", False) for i in range(12)]
    rows.append((99, "2024-02-01T03:20:00Z", 107.59, -6.88, "banjir", False))
    out = flood_labels.city_daily(_reports(rows), (JKT, BDG)).set_index("location")
    assert out.loc["jakarta", "n_reports"] == 0 and out.loc["jakarta", "n_excluded"] == 12
    assert out.loc["bandung", "n_reports"] == 1


def _hourly_item(lat, lon, values, start="2024-01-01T00:00"):
    times = pd.date_range(start, periods=len(values), freq="h").strftime("%Y-%m-%dT%H:%M").tolist()
    return {"latitude": lat, "longitude": lon, "hourly": {
        "time": times, "soil_moisture_0_to_7cm": values,
        "soil_moisture_7_to_28cm": values, "soil_moisture_28_to_100cm": values}}


def test_soil_moisture_daily_mean_needs_18_hours():
    values = [0.4] * 24 + [0.5] * 10 + [None] * 14  # hari kedua hanya 10 jam
    df = soil_moisture.daily_frame([_hourly_item(-6.2, 106.8, values)], (JKT,))
    assert df["date"].tolist() == [date(2024, 1, 1)]  # hari kedua kosong semua → dibuang
    assert df["sm_0_7cm"].iloc[0] == pytest.approx(0.4)


def test_soil_moisture_rejects_swapped_locations():
    with pytest.raises(ValueError, match="bukan jakarta"):
        soil_moisture.daily_frame([_hourly_item(-6.9, 107.6, [0.4] * 24)], (JKT,))


def test_chirps_negative_values_become_nan(tmp_path):
    for op, vals in {"mean": [3.5, -9999.0], "max": [10.0, 2.0]}.items():
        record = {"location": "jakarta", "op": op, "data": [
            {"date": "01/01/2020", "raw_value": vals[0]}, {"date": "01/02/2020", "raw_value": vals[1]}]}
        (tmp_path / f"jakarta_{op}.json").write_text(json.dumps(record))
    df = chirps.files_frame(tmp_path)
    assert df["chirps_mean_mm"].iloc[0] == 3.5 and np.isnan(df["chirps_mean_mm"].iloc[1])
    assert df["chirps_max_mm"].tolist() == [10.0, 2.0]


def test_chirps_request_box_is_closed_polygon_around_city():
    params = chirps_ingest.request_params(JKT, "max", date(2020, 1, 1), date(2020, 1, 5))
    ring = json.loads(params["geometry"])["coordinates"][0]
    assert ring[0] == ring[-1] and len(ring) == 5
    assert params["operationtype"] == "0" and params["begintime"] == "01/01/2020"
