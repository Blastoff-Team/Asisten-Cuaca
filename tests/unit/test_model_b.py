"""Model B: fitur tanpa kebocoran, persentil dari klimatologi, pembanding risk-v1."""

import numpy as np
import pandas as pd
import pytest

from pipeline import model_b as mb


def _series(values, start="2024-01-01"):
    return pd.Series(values, index=pd.date_range(start, periods=len(values), freq="D"), dtype=float)


def _soil(n, start="2024-01-01"):
    idx = pd.date_range(start, periods=n, freq="D")
    return pd.DataFrame({c: np.arange(n, dtype=float) for c in mb.SOIL_FEATURES}, index=idx)


def test_features_only_use_past_rain():
    rain = _series(np.arange(40))  # hujan hari ke-i = i mm
    f = mb.city_frame("jakarta", rain, _soil(40), _series(np.ones(40))).set_index("date")
    t = f.iloc[35]  # hari ke-35
    assert t["rain_t"] == 35 and t["rain_t1"] == 34
    assert t["rain_obs_3d"] == 33 + 32 + 31  # berakhir T−2
    assert t["rain_72h_v1"] == 34 + 33 + 32
    assert t["rain_obs_2d"] == 33 + 32
    assert t["sm_0_7cm"] == 35 - mb.SOIL_LAG_DAYS


def test_api_weights_recent_rain_most():
    rain = _series([0.0] * 31 + [10.0] + [0.0] * 8)  # satu hari hujan di hari ke-31
    f = mb.city_frame("jakarta", rain, _soil(40), _series(np.ones(40))).set_index("date")
    # hari ke-33: hujan hari ke-31 = T−2 → hari terbaru dalam jendela, bobot 1
    assert f.iloc[33]["api_obs"] == pytest.approx(10.0)
    assert f.iloc[34]["api_obs"] == pytest.approx(10.0 * mb.API_K)


def test_climate_ref_mid_rank_per_city_month():
    ref = mb.ClimateRef.fit(pd.DataFrame({
        "location": ["jakarta"] * 4, "date": pd.to_datetime(["2020-01-01", "2020-01-02", "2020-01-03", "2020-01-04"]),
        "v": [0.0, 0.0, 10.0, 20.0]}), "v")
    p = ref.percentile(pd.Series(["jakarta", "jakarta", "bogor"]), pd.Series(pd.to_datetime(["2030-01-05"] * 3)),
                       pd.Series([0.0, 15.0, 5.0]))
    assert p[0] == pytest.approx(0.25)   # seri dengan dua nol → setengah
    assert p[1] == pytest.approx(0.75)
    assert np.isnan(p[2])                # kota tanpa acuan → NaN, bukan tebakan


def test_monotonic_constraints_cover_physical_features_only():
    cons = dict(zip(mb.FEATURES, mb.MONOTONIC, strict=True))
    assert cons["rain_t"] == cons["sm_28_100cm"] == cons["q_t_pct"] == 1
    assert cons["month_sin"] == cons["city_jakarta"] == 0


def test_risk_v1_uses_flood_freq_only_where_production_has_it():
    df = pd.DataFrame({
        "location": ["jakarta", "bandung"], "date": pd.to_datetime(["2024-01-10"] * 2),
        "rain_72h_v1": [np.nan, np.nan], "rain_t": [0.0, 0.0], "q_t": [np.nan, np.nan], "q_t1": [np.nan, np.nan]})
    refs = {"rain_3d": mb.ClimateRef({}), "river": mb.ClimateRef({})}
    jkt, bdg = mb.risk_v1_score(df, refs)
    # Jakarta: forecast 0 (bobot 0,25) + riwayat penuh (0,20) → 0,20/0,45; Bandung: hanya prakiraan → 0
    assert jkt == round(100 * 0.20 / 0.45)
    assert bdg == 0


def test_hydro_year_groups_july_to_june():
    years = mb.hydro_year(pd.Series(pd.to_datetime(["2019-06-30", "2019-07-01", "2020-06-30"])))
    assert years.tolist() == [2018, 2019, 2019]
