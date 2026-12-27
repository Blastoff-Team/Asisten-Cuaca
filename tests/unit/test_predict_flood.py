"""Model B di produksi: sumber hujan per hari, kelembapan tanah, level, alasan, endpoint."""

from datetime import UTC, datetime, timedelta, timezone
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from pipeline import model_b as mb
from pipeline import predict_flood as pf
from pipeline.locations import PILOT_LOCATIONS

TARGET = pd.Timestamp("2026-01-31")


def _frame(value_fn, col, days=90, end=TARGET):
    dates = pd.date_range(end - pd.Timedelta(days=days), end, freq="D")
    return pd.DataFrame([{"location": loc.slug, "date": d, col: value_fn(d)} for loc in PILOT_LOCATIONS for d in dates])


def _inputs(era5_end=TARGET):
    era5 = _frame(lambda d: 1.0, "precip_mm", end=era5_end)           # ERA5: 1 mm/hari
    live = _frame(lambda d: 7.0, "precip_mm", end=TARGET)             # run best_match: 7 mm/hari
    soil_dates = pd.date_range(TARGET - pd.Timedelta(days=20), TARGET - pd.Timedelta(days=9), freq="D")  # berhenti T−9
    soil = pd.DataFrame([{"location": loc.slug, "date": d, **dict.fromkeys(mb.SOIL_FEATURES, 0.4)}
                         for loc in PILOT_LOCATIONS for d in soil_dates])
    river = _frame(lambda d: 10.0, "discharge_m3s", days=90, end=TARGET)
    refs = mb.fit_refs({"rain": era5.assign(date=era5["date"] - pd.DateOffset(years=3)),
                        "river": river.assign(date=river["date"] - pd.DateOffset(years=3))}, dev_end=TARGET)
    return era5, live, soil, river, refs


def test_target_and_today_always_come_from_forecast_run():
    era5, live, soil, river, refs = _inputs()  # ERA5 lengkap sampai T (mis. menghitung ulang tanggal lampau)
    row = pf.features_for(TARGET, era5, live, soil, river, refs).set_index("location").loc["jakarta"]
    assert row["rain_t"] == 7.0 and row["rain_t1"] == 7.0
    assert row["rain_obs_3d"] == 3.0  # T−2 ke belakang tetap ERA5


def test_days_missing_in_era5_are_filled_with_forecast_run():
    era5, live, soil, river, refs = _inputs(era5_end=TARGET - pd.Timedelta(days=5))  # ERA5 tertinggal 5 hari
    row = pf.features_for(TARGET, era5, live, soil, river, refs).set_index("location").loc["jakarta"]
    # obs 3 hari berakhir T−2: T−2, T−3, T−4 → semua sesudah akhir ERA5 (T−5) → 3 × 7 mm
    assert row["rain_obs_3d"] == 21.0
    assert row["rain_obs_7d"] == 3 * 7.0 + 4 * 1.0


def test_soil_uses_last_value_up_to_four_days_back():
    era5, live, soil, river, refs = _inputs()
    rows = pf.features_for(TARGET, era5, live, soil, river, refs)
    assert rows["sm_0_7cm"].eq(0.4).all()  # T−6 belum ada, T−9 dipakai (selisih 3 hari ≤ 4)
    soil_old = soil[soil["date"] <= TARGET - pd.Timedelta(days=11)]  # selisih 5 hari > 4 → kosong
    rows = pf.features_for(TARGET, era5, live, soil_old, river, refs)
    assert rows["sm_0_7cm"].isna().all()


def test_levels_follow_thresholds():
    assert [mb.prob_level(p) for p in (0.05, 0.19, 0.25, 0.6118, 0.9)] == ["Rendah", "Rendah", "Sedang", "Tinggi", "Tinggi"]


def test_drivers_name_weather_groups_only():
    rng = np.random.default_rng(0)
    X = pd.DataFrame(rng.normal(size=(200, len(mb.FEATURES))), columns=mb.FEATURES)
    y = (X["rain_t"] + X["city_jakarta"] > 0).astype(int)
    model = make_pipeline(StandardScaler(), LogisticRegression()).fit(X, y)
    row = X.iloc[[0]].copy()
    row[mb.FEATURES] = 0.0
    row["rain_t"], row["city_jakarta"] = 3.0, 3.0
    assert mb.drivers(model, row) == [["prakiraan hujan besok tinggi"]]  # kota tidak pernah jadi alasan
    assert mb.drivers(object(), row) == [[]]  # model bukan logreg → tidak ditebak


class _Conn:
    def __init__(self, rows):
        self.rows = rows

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def execute(self, *_):
        return SimpleNamespace(all=lambda: self.rows)


@pytest.mark.parametrize("days_ahead, stale", [(1, False), (0, True)])
def test_flood_outlook_contract(monkeypatch, days_ahead, stale):
    from api import main

    target = (datetime.now(timezone(timedelta(hours=7))) + timedelta(days=days_ahead)).date()
    issued = datetime(2026, 12, 27, 22, 30, tzinfo=UTC)
    rows = [SimpleNamespace(location="bogor", target_date=target, model_name="siaganusa-banjir", model_version="1",
                            issued_at=issued, prob=0.05, level="Rendah", warning=False, drivers=[]),
            SimpleNamespace(location="jakarta", target_date=target, model_name="siaganusa-banjir", model_version="1",
                            issued_at=issued, prob=0.6512, level="Tinggi", warning=True, drivers=["hujan hari ini"])]
    monkeypatch.setattr(main, "engine", SimpleNamespace(connect=lambda: _Conn(rows)))
    out = main.flood_outlook.__wrapped__()  # tanpa cache memori
    assert out.stale is stale and out.model_version == "siaganusa-banjir@champion v1"
    first = out.cities[0]
    assert (first.location, first.probability, first.warning, first.drivers) == ("jakarta", 0.651, True, ["hujan hari ini"])
    assert first.date == target.isoformat() and out.generated_at.endswith("+07:00")


def test_flood_outlook_empty_table(monkeypatch):
    from api import main

    monkeypatch.setattr(main, "engine", SimpleNamespace(connect=lambda: _Conn([])))
    out = main.flood_outlook.__wrapped__()
    assert out.cities == [] and out.stale is True

