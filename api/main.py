"""API SIAGA NUSA (FastAPI) · menyajikan data pipeline ke dasbor dan ke agen Tanya.

    uvicorn api.main:app --reload --port 8010
    → dasbor  http://localhost:8010/
    → dokumentasi interaktif  http://localhost:8010/docs

Pola sesi 10 & 11: model respons Pydantic, endpoint publik read-only, dan pengamanan lewat
dependency (`X-API-Key` + batas request per IP, lihat api/security.py).
"""

import functools
import json
import logging
import threading
import time
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

from fastapi import APIRouter, BackgroundTasks, Depends, FastAPI, HTTPException, Query, Request
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

from api import security
from api.logic import REGION_NAMES, TZ_ABBR, cell_center, local_iso, summarize
from api.schemas import (
    BmkgBlock,
    BmkgForecast,
    ChatRequest,
    ChatResponse,
    CityRisk,
    CitySummary,
    CityWarnings,
    DailyRain,
    DataRanges,
    FloodCell,
    FloodChance,
    FloodOutlook,
    FloodRegion,
    FloodReport,
    FloodSummary,
    Forecast,
    ForecastRun,
    ForecastSummary,
    HourValue,
    JobStatus,
    MapCity,
    QuarantineCount,
    RainChance,
    RainHistory,
    RainOutlook,
    RiskComponent,
    RiskOverview,
    RiverDay,
    RiverSeries,
    SourceStatus,
    Status,
    WarningsOverview,
    WeatherAlert,
    WeatherMap,
)
from pipeline.config import REPO_ROOT, settings
from pipeline.db import engine
from pipeline.locations import PILOT_LOCATIONS
from pipeline.rainfall import bmkg_category
from pipeline.risk import FORECAST_SCORE, flood_freq_score, percentile, risk_index, tail_score
from pipeline.rivers import RIVER_POINTS

log = logging.getLogger(__name__)
LOCATIONS = {loc.slug: loc for loc in PILOT_LOCATIONS}
RIVERS = {p.location: p for p in RIVER_POINTS}
MONTHS = ["", "Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]
RAIN_MIN_HOURS = 60  # hujan 72 jam dianggap ada kalau ≥60 jam tercakup run Open-Meteo
WINDOW_HOURS = 24

def _warm_embeddings() -> None:
    """Muat model embedding RAG (e5 + BM25) supaya pertanyaan panduan pertama tidak menunggu ±5 detik.
    Gagal (mis. model belum diunduh) tidak menghentikan API."""
    try:
        from pipeline import knowledge
        knowledge.embed_texts(["pemanasan"], task="query")
        knowledge.sparse_texts(["pemanasan"], task="query")
        log.info("model embedding RAG siap")
    except Exception:
        log.warning("model embedding RAG belum bisa dimuat", exc_info=True)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    threading.Thread(target=_warm_embeddings, daemon=True).start()  # tidak menahan startup
    yield


app = FastAPI(
    lifespan=lifespan,
    title="SIAGA NUSA API",
    description="Cuaca dan risiko banjir dari data BMKG, Open-Meteo, dan PetaBencana. Bukan sistem peringatan dini resmi.",
    version="0.2.0",
)
# Semua endpoint data di bawah /api: batas request per IP (X-API-Key valid dibebaskan).
router = APIRouter(prefix="/api", dependencies=[Depends(security.rate_limit)])


# Basic auth opsional: mengunci SELURUH situs (dasbor + API) selama tahap uji. Kosongkan
# BASIC_AUTH_PASSWORD untuk membuka dasbor ke publik; pengaman di api/security.py tetap berlaku.
# Berlaku juga di Docker. /health dikecualikan untuk pemantauan; X-API-Key valid juga lolos
# (skrip/Postman). Catatan Vercel: middleware membuat file statis disajikan dari function, bukan CDN.
if settings.basic_auth_password:
    import base64
    import secrets as _secrets

    from fastapi.responses import Response

    _expected = base64.b64encode(f"{settings.basic_auth_user}:{settings.basic_auth_password}".encode()).decode()

    @app.middleware("http")
    async def _basic_auth(request: Request, call_next):
        if request.url.path == "/health" or security.key_valid(request.headers.get("x-api-key")):
            return await call_next(request)
        header = request.headers.get("authorization", "")
        if header.startswith("Basic ") and _secrets.compare_digest(header[6:].strip(), _expected):
            return await call_next(request)
        return Response("Butuh login", status_code=401, headers={"WWW-Authenticate": 'Basic realm="SIAGA NUSA"'})


_caches: list[dict] = []


def cached(ttl: int | None = None):
    """Simpan hasil endpoint di memori proses selama `ttl` detik (default API_CACHE_S; 0 = mati).

    Data hanya berubah tiap 15–60 menit, jadi dasbor yang dibuka banyak orang tidak perlu menembak
    database di setiap kunjungan. Exception tidak di-cache. Dipasang DI BAWAH @router.get supaya
    FastAPI tetap membaca signature asli (lewat functools.wraps)."""
    def deco(fn):
        store: dict = {}
        _caches.append(store)

        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            seconds = settings.api_cache_s if ttl is None else min(ttl, settings.api_cache_s)
            if seconds <= 0:
                return fn(*args, **kwargs)
            key = (args, tuple(sorted(kwargs.items())))
            now = time.monotonic()
            hit = store.get(key)
            if hit and hit[0] > now:
                return hit[1]
            value = fn(*args, **kwargs)
            if len(store) > 256:  # kombinasi query param tak terbatas → jangan tumbuh terus
                store.clear()
            store[key] = (now + seconds, value)
            return value
        return wrapper
    return deco


def clear_caches() -> None:
    for store in _caches:
        store.clear()


def _window_start() -> datetime:
    return datetime.now(UTC).replace(minute=0, second=0, microsecond=0)


def _location(slug: str):
    loc = LOCATIONS.get(slug)
    if loc is None:
        raise HTTPException(status_code=404, detail=f"Lokasi '{slug}' tidak ada. Pilihan: {', '.join(LOCATIONS)}")
    return loc


# ---------------------------------------------------------------------------
# Publik
# ---------------------------------------------------------------------------
_health_pool = None
HEALTH_TIMEOUT_S = 5


def _ping_db() -> None:
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))


@app.get("/health", tags=["Publik"])
def health() -> dict:
    """Cek DB dengan batas waktu. Pooler Supabase bisa menerima koneksi tapi tidak pernah menjawab
    kalau database di belakangnya mati (14 Des 2026): tanpa batas, health check menggantung sampai
    Vercel memutusnya di 60 detik. psycopg tidak punya timeout query sisi klien, jadi dicek di thread."""
    global _health_pool
    from concurrent.futures import ThreadPoolExecutor
    from concurrent.futures import TimeoutError as FutureTimeout

    _health_pool = _health_pool or ThreadPoolExecutor(max_workers=2, thread_name_prefix="health")
    try:
        _health_pool.submit(_ping_db).result(timeout=HEALTH_TIMEOUT_S)
        return {"status": "ok", "db": "ok"}
    except FutureTimeout:
        raise HTTPException(status_code=503, detail=f"database: tidak menjawab dalam {HEALTH_TIMEOUT_S} detik") from None
    except Exception as exc:  # health check tidak boleh melempar
        raise HTTPException(status_code=503, detail=f"database: {type(exc).__name__}") from exc


def _latest_runs(conn, slug: str) -> list[datetime]:
    """Dua run Open-Meteo terbaru (sama dengan v_hourly_runs run_rank <= 2). Langsung ke tabel: view
    mengelompokkan SEMUA run kota itu, sedangkan ini berhenti setelah 2 nilai di indeks primer
    (±9 blok vs ±230 blok; di Supabase free, pembacaan blok menghabiskan kuota Disk IO)."""
    return list(conn.execute(text(
        "SELECT DISTINCT issued_at FROM forecast_hourly WHERE location = :loc ORDER BY issued_at DESC LIMIT 2"
    ), {"loc": slug}).scalars())


def _hours(conn, slug: str, issued_at: datetime, start: datetime) -> list[tuple[datetime, float | None, float | None]]:
    rows = conn.execute(text("""
        SELECT valid_at, precip_mm, precip_prob_pct FROM forecast_hourly
        WHERE location = :loc AND issued_at = :issued AND valid_at >= :start AND valid_at < :end
        ORDER BY valid_at
    """), {"loc": slug, "issued": issued_at, "start": start, "end": start + timedelta(hours=WINDOW_HOURS)})
    return [(r.valid_at, r.precip_mm, r.precip_prob_pct) for r in rows]


@router.get("/cities", response_model=list[CitySummary], tags=["Prakiraan"])
@cached()
def cities() -> list[CitySummary]:
    """Total hujan 24 jam ke depan per kota pilot, dari run Open-Meteo terbaru."""
    start = _window_start()
    out = []
    with engine.connect() as conn:
        for loc in PILOT_LOCATIONS:
            runs = _latest_runs(conn, loc.slug)
            if not runs:
                out.append(CitySummary(slug=loc.slug, city=loc.city, tz_abbr=TZ_ABBR[loc.tz], issued_at=None,
                                       total_24h_mm=None, category=None, peak_at=None, peak_mm=None))
                continue
            hours = _hours(conn, loc.slug, runs[0], start)
            s = summarize([(t, p) for t, p, _ in hours], None)
            out.append(CitySummary(
                slug=loc.slug, city=loc.city, tz_abbr=TZ_ABBR[loc.tz], issued_at=local_iso(runs[0], loc.tz),
                total_24h_mm=s["total_mm"], category=s["category"],
                peak_at=local_iso(s["peak_at"], loc.tz), peak_mm=s["peak_mm"],
            ))
    return out


@router.get("/forecast/{slug}", response_model=Forecast, tags=["Prakiraan"])
@cached()
def forecast(slug: str) -> Forecast:
    """Prakiraan per jam 24 jam ke depan: run terbaru vs sebelumnya, plus prakiraan resmi BMKG per 3 jam."""
    loc = _location(slug)
    start = _window_start()
    iso = lambda ts: local_iso(ts, loc.tz)  # noqa: E731
    with engine.connect() as conn:
        runs = _latest_runs(conn, slug)
        latest = previous = summary = None
        if runs:
            lat_hours = _hours(conn, slug, runs[0], start)
            latest = ForecastRun(issued_at=iso(runs[0]), hours=[
                HourValue(valid_at=iso(t), precip_mm=p, precip_prob_pct=pr) for t, p, pr in lat_hours])
            prev_map = None
            if len(runs) > 1:
                prev_hours = _hours(conn, slug, runs[1], start)
                prev_map = {t: p for t, p, _ in prev_hours}
                previous = ForecastRun(issued_at=iso(runs[1]), hours=[
                    HourValue(valid_at=iso(t), precip_mm=p, precip_prob_pct=pr) for t, p, pr in prev_hours])
            s = summarize([(t, p) for t, p, _ in lat_hours], prev_map)
            summary = ForecastSummary(**{k: iso(v) if isinstance(v, datetime) else v for k, v in s.items()})

        # BMKG: blok 3 jam yang beririsan dengan jendela (blok yang sedang berjalan ikut).
        rows = conn.execute(text("""
            SELECT analysis_at, first_fetched_at, valid_at, weather_desc, precip_mm, temperature_c
            FROM v_bmkg_latest
            WHERE location = :loc AND valid_at > :start - INTERVAL '3 hours' AND valid_at < :end
            ORDER BY valid_at
        """), {"loc": slug, "start": start, "end": start + timedelta(hours=WINDOW_HOURS)}).all()
        bmkg = None
        if rows:
            bmkg = BmkgForecast(
                area=loc.name.split("(")[-1].rstrip(")"),
                analysis_at=iso(rows[0].analysis_at), first_fetched_at=iso(rows[0].first_fetched_at),
                blocks=[BmkgBlock(valid_at=iso(r.valid_at), weather_desc=r.weather_desc, precip_mm=r.precip_mm,
                                  temperature_c=r.temperature_c) for r in rows],
            )
    return Forecast(slug=slug, city=loc.city, tz_abbr=TZ_ABBR[loc.tz], window_start=iso(start),
                    latest=latest, previous=previous, summary=summary, bmkg=bmkg)


@router.get("/map", response_model=WeatherMap, tags=["Prakiraan"])
@cached()
def weather_map() -> WeatherMap:
    """Semua kota pilot dengan hujan per jam 24 jam ke depan (untuk animasi peta), satu panggilan."""
    start = _window_start()
    out = []
    with engine.connect() as conn:
        for loc in PILOT_LOCATIONS:
            iso = lambda ts, tz=loc.tz: local_iso(ts, tz)  # noqa: E731
            runs = _latest_runs(conn, loc.slug)
            hours = _hours(conn, loc.slug, runs[0], start) if runs else []
            s = summarize([(t, p) for t, p, _ in hours], None) if hours else {"total_mm": None, "category": None}
            now = conn.execute(text("""
                SELECT weather_desc FROM v_bmkg_latest
                WHERE location = :loc AND valid_at <= :t ORDER BY valid_at DESC LIMIT 1
            """), {"loc": loc.slug, "t": start}).scalar()
            out.append(MapCity(
                slug=loc.slug, city=loc.city, tz_abbr=TZ_ABBR[loc.tz], lat=loc.lat, lon=loc.lon,
                issued_at=iso(runs[0]) if runs else None, total_24h_mm=s["total_mm"], category=s["category"],
                hours=[HourValue(valid_at=iso(t), precip_mm=p, precip_prob_pct=pr) for t, p, pr in hours],
                bmkg_now=now,
            ))
    return WeatherMap(window_start=local_iso(start, "Asia/Jakarta"), cities=out)


@router.get("/history/{slug}", response_model=RainHistory, tags=["Prakiraan"])
@cached()
def history(slug: str, days: int = Query(30, ge=1, le=3650)) -> RainHistory:
    """Hujan harian ERA5 (reanalysis, tertinggal ±5 hari) dengan akumulasi 3 dan 7 hari."""
    loc = _location(slug)
    with engine.connect() as conn:
        rows = conn.execute(text("""
            SELECT date, precip_mm, precip_3d_mm, precip_7d_mm, category FROM v_obs_rolling
            WHERE location = :loc ORDER BY date DESC LIMIT :n
        """), {"loc": slug, "n": days}).all()
    return RainHistory(slug=slug, city=loc.city, days=[
        DailyRain(date=r.date.isoformat(), precip_mm=r.precip_mm, precip_3d_mm=r.precip_3d_mm,
                  precip_7d_mm=r.precip_7d_mm, category=r.category) for r in reversed(rows)])


@router.get("/floods", response_model=FloodSummary, tags=["Banjir"])
@cached()
def floods(days: int = Query(365, ge=1, le=3650), recent: int = Query(12, ge=0, le=100)) -> FloodSummary:
    """Laporan banjir warga Jabodetabek (PetaBencana, belum terverifikasi). Laporan latihan/uji tidak dihitung."""
    tz = "Asia/Jakarta"
    with engine.connect() as conn:
        latest_at = conn.execute(text("SELECT MAX(created_at) FROM flood_reports WHERE exclusion_reason IS NULL")).scalar()
        params = {"since": datetime.now(UTC) - timedelta(days=days)}
        counts = conn.execute(text("""
            SELECT COUNT(*) FILTER (WHERE exclusion_reason IS NULL)     AS used,
                   COUNT(*) FILTER (WHERE exclusion_reason IS NOT NULL) AS excluded,
                   COUNT(*) FILTER (WHERE exclusion_reason IS NULL AND created_at > NOW() - INTERVAL '7 days') AS last7
            FROM flood_reports WHERE created_at >= :since
        """), params).one()
        cells = conn.execute(text("""
            SELECT cell, COUNT(*) AS n FROM flood_reports
            WHERE exclusion_reason IS NULL AND created_at >= :since GROUP BY cell
        """), params).all()
        regions = conn.execute(text("""
            SELECT region_code, COUNT(*) AS n FROM flood_reports
            WHERE exclusion_reason IS NULL AND created_at >= :since
            GROUP BY region_code ORDER BY n DESC
        """), params).all()
        items = conn.execute(text("""
            SELECT created_at, lon, lat, region_code, flood_depth_cm, text FROM flood_reports
            WHERE exclusion_reason IS NULL ORDER BY created_at DESC LIMIT :n
        """), {"n": recent}).all()
    region_name = lambda code: REGION_NAMES.get(code or "", "Tanpa kode wilayah")  # noqa: E731
    return FloodSummary(
        window_days=days, latest_report_at=local_iso(latest_at, tz),
        n_used=counts.used, n_excluded=counts.excluded, n_last_7d=counts.last7,
        cells=[FloodCell(lon=lon, lat=lat, n=r.n) for r in cells for lon, lat in [cell_center(r.cell)]],
        regions=[FloodRegion(region_code=r.region_code, name=region_name(r.region_code), n=r.n) for r in regions],
        recent=[FloodReport(created_at=local_iso(r.created_at, tz), lon=r.lon, lat=r.lat,
                            region=region_name(r.region_code), flood_depth_cm=r.flood_depth_cm,
                            text=(r.text or "")[:280] or None) for r in items],
    )


# ---------------------------------------------------------------------------
# Indeks risiko banjir (rule-based v1, lihat pipeline/risk.py)
# ---------------------------------------------------------------------------
def _fmt(x: float, nd: int = 1) -> str:
    return f"{x:.{nd}f}".replace(".", ",")


def _city_risk(conn, loc, start: datetime, month: int) -> CityRisk:
    mon = MONTHS[month]
    comps: list[RiskComponent] = []

    # 1. Hujan 72 jam terakhir (estimasi model) vs jumlah 3 hari ERA5 bulan yang sama.
    rain = conn.execute(text("""
        SELECT COUNT(precip_mm) AS n, SUM(precip_mm) AS mm FROM v_rain_recent_est
        WHERE location = :loc AND valid_at >= :start - INTERVAL '72 hours' AND valid_at < :start
    """), {"loc": loc.slug, "start": start}).one()
    ref = conn.execute(text("""
        SELECT precip_3d_mm::float FROM v_obs_rolling
        WHERE location = :loc AND EXTRACT(MONTH FROM date) = :m AND precip_3d_mm IS NOT NULL
    """), {"loc": loc.slug, "m": month}).scalars().all()
    if rain.n >= RAIN_MIN_HOURS and ref:
        mm = round(float(rain.mm), 1)
        p = percentile(mm, ref)
        comps.append(RiskComponent(
            key="rain_72h", label="Hujan 72 jam terakhir", source="DATA MODEL CUACA", available=True,
            score=tail_score(p), weight=None, value=mm, unit="mm", percentile=round(p, 3),
            detail=f"{_fmt(mm)} mm (estimasi model), persentil {round(p * 100)} untuk 3 hari di bulan {mon}"))
    else:
        comps.append(RiskComponent(
            key="rain_72h", label="Hujan 72 jam terakhir", source="DATA MODEL CUACA", available=False, score=None,
            weight=None, value=None, unit="mm", percentile=None,
            detail=f"Hanya {rain.n} dari 72 jam tercakup snapshot prakiraan"))

    # 2. Prakiraan 24 jam ke depan (run Open-Meteo terbaru) → kategori BMKG.
    runs = _latest_runs(conn, loc.slug)
    hours = _hours(conn, loc.slug, runs[0], start) if runs else []
    total = summarize([(t, p) for t, p, _ in hours], None)["total_mm"] if hours else None
    if total is not None:
        cat = bmkg_category(total) or "tidak hujan"
        comps.append(RiskComponent(
            key="forecast", label="Prakiraan 24 jam", source="DATA MODEL CUACA", available=True,
            score=FORECAST_SCORE[cat], weight=None, value=total, unit="mm", percentile=None,
            detail=f"{_fmt(total)} mm, kategori {cat} (skala harian BMKG)"))
    else:
        comps.append(RiskComponent(
            key="forecast", label="Prakiraan 24 jam", source="DATA MODEL CUACA", available=False, score=None,
            weight=None, value=None, unit="mm", percentile=None, detail="Belum ada run Open-Meteo"))

    # 3. Debit sungai: maksimum hari ini–besok (UTC) vs riwayat bulan yang sama.
    river = RIVERS.get(loc.slug)
    q = None
    if river:
        q = conn.execute(text("""
            SELECT MAX(discharge_m3s) FROM river_daily
            WHERE point = :pt AND date BETWEEN :d AND :d + 1
        """), {"pt": river.slug, "d": start.date()}).scalar()
    if q is not None:
        ref = conn.execute(text("""
            SELECT discharge_m3s::float FROM river_daily
            WHERE point = :pt AND NOT is_forecast AND EXTRACT(MONTH FROM date) = :m
        """), {"pt": river.slug, "m": month}).scalars().all()
        p = percentile(q, ref)
        comps.append(RiskComponent(
            key="river", label=f"Debit {river.river}", source="DATA MODEL CUACA", available=p is not None,
            score=tail_score(p), weight=None, value=round(q, 1), unit="m³/s",
            percentile=round(p, 3) if p is not None else None,
            detail=f"{_fmt(q)} m³/s hari ini–besok (GloFAS), persentil {round(p * 100)} untuk bulan {mon}"
                   if p is not None else "Riwayat debit belum ada"))
    else:
        comps.append(RiskComponent(
            key="river", label="Debit sungai", source="DATA MODEL CUACA", available=False, score=None, weight=None,
            value=None, unit="m³/s", percentile=None, detail="Data debit GloFAS belum dimuat"))

    # 4. Frekuensi banjir historis (hanya di cakupan laporan PetaBencana).
    ff = conn.execute(text("SELECT flood_days, season_days, freq::float AS freq FROM v_flood_season_freq WHERE location = :loc"),
                      {"loc": loc.slug}).one_or_none()
    if ff:
        comps.append(RiskComponent(
            key="flood_freq", label="Riwayat laporan banjir", source="LAPORAN WARGA", available=True,
            score=flood_freq_score(ff.freq), weight=None, value=round(ff.freq, 4), unit="proporsi hari",
            percentile=None,
            detail=f"{ff.flood_days} dari {ff.season_days} hari musim hujan 2017–2025 ada laporan ≤5 km"))
    else:
        comps.append(RiskComponent(
            key="flood_freq", label="Riwayat laporan banjir", source="LAPORAN WARGA", available=False, score=None,
            weight=None, value=None, unit="proporsi hari", percentile=None,
            detail="Laporan warga PetaBencana baru dikumpulkan untuk Jabodetabek"))

    result = risk_index({c.key: c.score for c in comps})
    for c in comps:
        c.weight = round(result["weights"].get(c.key), 3) if c.key in result["weights"] else None
    return CityRisk(slug=loc.slug, city=loc.city, score=result["score"], level=result["level"],
                    method_version=result["method_version"], components=comps)


@router.get("/risk", response_model=RiskOverview, tags=["Risiko"])
@cached()
def risk() -> RiskOverview:
    """Indeks risiko banjir rule-based (0–100, Rendah/Sedang/Tinggi) per kota, dengan rincian komponen."""
    start = _window_start()
    month = datetime.now(ZoneInfo("Asia/Jakarta")).month
    with engine.connect() as conn:
        cities = [_city_risk(conn, loc, start, month) for loc in PILOT_LOCATIONS]
    return RiskOverview(computed_at=local_iso(datetime.now(UTC), "Asia/Jakarta"), month=month, cities=cities)


@router.get("/river/{slug}", response_model=RiverSeries, tags=["Risiko"])
@cached()
def river(slug: str, days: int = Query(60, ge=7, le=3650)) -> RiverSeries:
    """Debit harian GloFAS titik sungai kota: riwayat `days` hari + prakiraan, dengan median & p90 bulan ini."""
    loc = _location(slug)
    pt = RIVERS[slug]
    month = datetime.now(ZoneInfo("Asia/Jakarta")).month
    with engine.connect() as conn:
        rows = conn.execute(text("""
            SELECT date, discharge_m3s, is_forecast FROM river_daily
            WHERE point = :pt AND date > CURRENT_DATE - :n ORDER BY date
        """), {"pt": pt.slug, "n": days}).all()
        q = conn.execute(text("""
            SELECT percentile_cont(0.5) WITHIN GROUP (ORDER BY discharge_m3s) AS p50,
                   percentile_cont(0.9) WITHIN GROUP (ORDER BY discharge_m3s) AS p90
            FROM river_daily WHERE point = :pt AND NOT is_forecast AND EXTRACT(MONTH FROM date) = :m
        """), {"pt": pt.slug, "m": month}).one()
    r1 = lambda x: round(x, 1) if x is not None else None  # noqa: E731
    return RiverSeries(slug=slug, city=loc.city, point=pt.slug, river=pt.river, lat=pt.lat, lon=pt.lon,
                       confidence=pt.confidence, note=pt.note, month_p50_m3s=r1(q.p50), month_p90_m3s=r1(q.p90),
                       days=[RiverDay(date=r.date.isoformat(), discharge_m3s=round(r.discharge_m3s, 2),
                                      is_forecast=r.is_forecast) for r in rows])


@router.get("/rain-outlook", response_model=RainOutlook, tags=["Prediksi"])
@cached()
def rain_outlook() -> RainOutlook:
    """Model A: peluang hujan sedang ke atas (≥20 mm sehari) untuk hari prediksi terbaru, per kota."""
    tomorrow = (datetime.now(ZoneInfo("Asia/Jakarta")) + timedelta(days=1)).date()
    with engine.connect() as conn:
        rows = conn.execute(text("""
            SELECT DISTINCT ON (location) location, target_date, model_name, model_version, issued_at, prob, level
            FROM rain_predictions
            WHERE target_date = (SELECT MAX(target_date) FROM rain_predictions)
            ORDER BY location, issued_at DESC
        """)).all()
    if not rows:
        return RainOutlook(target_date=None, stale=True, model_name=None, model_version=None, cities=[])
    return RainOutlook(
        target_date=rows[0].target_date.isoformat(), stale=rows[0].target_date < tomorrow,
        model_name=rows[0].model_name, model_version=rows[0].model_version,
        cities=[RainChance(slug=r.location, city=LOCATIONS[r.location].city, prob=round(r.prob, 3), level=r.level,
                           issued_at=local_iso(r.issued_at, "Asia/Jakarta"))
                for r in rows if r.location in LOCATIONS],
    )

@router.get("/flood-outlook", response_model=FloodOutlook, tags=["Prediksi"])
@cached()
def flood_outlook() -> FloodOutlook:
    """Model B: peluang ada laporan banjir besok per kota (perkiraan model, bukan peringatan resmi).

    `warning` = level Tinggi. Dengan model v1 praktis hanya Jakarta yang pernah mencapainya (notebook 05)."""
    tomorrow = (datetime.now(ZoneInfo("Asia/Jakarta")) + timedelta(days=1)).date()
    with engine.connect() as conn:
        rows = conn.execute(text("""
            SELECT DISTINCT ON (location) location, target_date, model_name, model_version, issued_at,
                   prob, level, warning, drivers
            FROM flood_predictions
            WHERE target_date = (SELECT MAX(target_date) FROM flood_predictions)
            ORDER BY location, issued_at DESC
        """)).all()
    if not rows:
        return FloodOutlook(generated_at=None, target_date=None, stale=True, model_name=None, model_version=None, cities=[])
    latest = max(r.issued_at for r in rows)
    return FloodOutlook(
        generated_at=local_iso(latest, "Asia/Jakarta"), target_date=rows[0].target_date.isoformat(),
        stale=rows[0].target_date < tomorrow, model_name=rows[0].model_name,
        model_version=f"{rows[0].model_name}@champion v{rows[0].model_version}",
        cities=[FloodChance(location=r.location, city=LOCATIONS[r.location].city, date=r.target_date.isoformat(),
                            probability=round(r.prob, 3), level=r.level, warning=r.warning, drivers=list(r.drivers or []),
                            issued_at=local_iso(r.issued_at, "Asia/Jakarta"))
                for r in sorted(rows, key=lambda r: -r.prob) if r.location in LOCATIONS],
    )


WARNING_RADIUS_KM = 30  # pilihan tim: poligon peringatan dalam 30 km dari titik data kota dianggap relevan
ALERTS_STALE_MIN = 90  # tiga kali jadwal alerts.yml (30 menit)


@router.get("/warnings", response_model=WarningsOverview, tags=["Peringatan"])
@cached(120)
def warnings() -> WarningsOverview:
    """Peringatan dini cuaca BMKG (nowcast) yang masih berlaku di sekitar kota pilot, dicocokkan per poligon."""
    tz = "Asia/Jakarta"
    with engine.connect() as conn:
        last = conn.execute(text(
            "SELECT MAX(finished_at) FROM ingest_runs WHERE job = 'alerts_bmkg' AND status = 'ok'")).scalar()
        n_nat = conn.execute(text(
            "SELECT COUNT(*) FROM weather_alerts WHERE expires_at > NOW() AND COALESCE(msg_type, '') <> 'Cancel'")).scalar()
        rows = conn.execute(text("""
            SELECT l.slug, a.identifier, a.event, a.headline, a.effective_at, a.expires_at, a.places, a.urgency,
                   a.severity, a.certainty, a.infographic_url, a.cap_url, ST_AsGeoJSON(a.geom, 4) AS gj,
                   ST_Distance(a.geom::geography, ST_SetSRID(ST_MakePoint(l.lon, l.lat), 4326)::geography) / 1000 AS km
            FROM locations l
            JOIN weather_alerts a
              ON a.expires_at > NOW() AND COALESCE(a.msg_type, '') <> 'Cancel'
             AND ST_DWithin(a.geom::geography, ST_SetSRID(ST_MakePoint(l.lon, l.lat), 4326)::geography, :r)
            ORDER BY l.slug, km
        """), {"r": WARNING_RADIUS_KM * 1000}).all()
    by_city: dict[str, list[WeatherAlert]] = {}
    features, seen = [], set()
    for r in rows:
        by_city.setdefault(r.slug, []).append(WeatherAlert(
            identifier=r.identifier, event=r.event, headline=r.headline,
            effective_at=local_iso(r.effective_at, LOCATIONS[r.slug].tz), expires_at=local_iso(r.expires_at, LOCATIONS[r.slug].tz),
            distance_km=round(r.km, 1), places=(r.places or [])[:15], n_places=len(r.places or []),
            urgency=r.urgency, severity=r.severity, certainty=r.certainty,
            infographic_url=r.infographic_url, cap_url=r.cap_url))
        if r.identifier not in seen and r.gj:
            seen.add(r.identifier)
            features.append({"type": "Feature", "geometry": json.loads(r.gj), "properties": {
                "identifier": r.identifier, "event": r.event, "headline": r.headline,
                "expires_at": local_iso(r.expires_at, LOCATIONS[r.slug].tz)}})
    now = datetime.now(UTC)
    return WarningsOverview(
        checked_at=local_iso(now, tz), last_fetch_at=local_iso(last, tz),
        stale=last is None or now - last > timedelta(minutes=ALERTS_STALE_MIN),
        radius_km=WARNING_RADIUS_KM, n_active_national=n_nat,
        cities=[CityWarnings(slug=loc.slug, city=loc.city, alerts=by_city.get(loc.slug, [])) for loc in PILOT_LOCATIONS],
        geojson={"type": "FeatureCollection", "features": features},
    )


@router.get("/status", response_model=Status, tags=["Status"])
@cached(60)
def status() -> Status:
    """Kesegaran tiap sumber, job pipeline terakhir, dan isi karantina."""
    tz = "Asia/Jakarta"
    with engine.connect() as conn:
        sources = conn.execute(text("SELECT * FROM v_source_freshness ORDER BY source")).all()
        jobs = conn.execute(text("""
            SELECT DISTINCT ON (job) job, status, started_at, finished_at, rows_read, rows_loaded, rows_rejected, detail
            FROM ingest_runs ORDER BY job, started_at DESC
        """)).all()
        quarantine = conn.execute(text(
            "SELECT job, reason, COUNT(*) AS n FROM quarantine GROUP BY job, reason ORDER BY job, n DESC")).all()
        era5_last = conn.execute(text("SELECT MAX(date) FROM obs_daily WHERE dataset = 'era5'")).scalar()
        river_last = conn.execute(text("SELECT MAX(date) FROM river_daily WHERE NOT is_forecast")).scalar()
        fl = conn.execute(text("""
            SELECT MAX(created_at) FILTER (WHERE exclusion_reason IS NULL) AS last_at,
                   COUNT(*) FILTER (WHERE exclusion_reason IS NULL) AS used,
                   COUNT(*) FILTER (WHERE exclusion_reason IS NOT NULL) AS excluded
            FROM flood_reports
        """)).one()
    return Status(
        checked_at=local_iso(datetime.now(UTC), tz),
        sources=[SourceStatus(source=s.source, last_fetched_at=local_iso(s.last_fetched_at, tz),
                              last_ok_at=local_iso(s.last_ok_at, tz), n_locations_ok_last=s.n_locations_ok_last,
                              n_locations=s.n_locations, n_failed_24h=s.n_failed_24h) for s in sources],
        jobs=[JobStatus(job=j.job, status=j.status, started_at=local_iso(j.started_at, tz),
                        finished_at=local_iso(j.finished_at, tz), rows_read=j.rows_read, rows_loaded=j.rows_loaded,
                        rows_rejected=j.rows_rejected, detail=j.detail) for j in jobs],
        quarantine=[QuarantineCount(job=q.job, reason=q.reason[:160], n=q.n) for q in quarantine],
        ranges=DataRanges(era5_last_date=era5_last.isoformat() if era5_last else None,
                          river_last_date=river_last.isoformat() if river_last else None,
                          flood_last_report_at=local_iso(fl.last_at, tz),
                          flood_reports_used=fl.used, flood_reports_excluded=fl.excluded),
    )


# ---------------------------------------------------------------------------
# Agen Tanya (Gemini + tools, lihat api/agent/)
# ---------------------------------------------------------------------------
def _agent_daily_used() -> int:
    """Pertanyaan yang memakai LLM dalam 24 jam terakhir (model terisi), dari DB supaya berlaku
    lintas instance Vercel. DB gagal dibaca → 0 (jangan matikan agen karena log)."""
    try:
        with engine.connect() as conn:
            return conn.execute(text(
                "SELECT COUNT(*) FROM agent_logs WHERE asked_at > NOW() - INTERVAL '24 hours' AND model IS NOT NULL"
            )).scalar_one()
    except Exception:
        log.warning("gagal menghitung pemakaian agen harian", exc_info=True)
        return 0


def _log_agent(question: str, res, error: str | None = None) -> None:
    try:
        with engine.begin() as conn:
            conn.execute(text("""
                INSERT INTO agent_logs (question, status, model, rounds, tools, duration_ms, input_tokens,
                                        output_tokens, checks, detail)
                VALUES (:q, :status, :model, :rounds, CAST(:tools AS jsonb), :ms, :tin, :tout, CAST(:checks AS jsonb), :detail)
            """), {
                "q": question[:500], "status": res.status if res else "error", "model": res.model if res else None,
                "rounds": res.rounds if res else 0,
                "tools": json.dumps([vars(s) for s in res.steps] if res else [], ensure_ascii=False, default=str),
                "ms": res.duration_ms if res else None, "tin": res.input_tokens if res else None,
                "tout": res.output_tokens if res else None,
                "checks": json.dumps(res.checks if res else None, ensure_ascii=False), "detail": error,
            })
    except Exception:  # log tidak boleh menjatuhkan jawaban
        log.exception("gagal menulis agent_logs")


_answer_cache: dict[str, tuple[float, ChatResponse]] = {}


def _cache_key(req: ChatRequest) -> str | None:
    """Hanya pertanyaan pembuka (tanpa riwayat) yang di-cache; dinormalkan huruf kecil + spasi."""
    return None if req.history else " ".join(req.message.lower().split())


def _respond(res) -> ChatResponse:
    from api.agent import guard

    return ChatResponse(answer=res.answer, status=res.status, steps=[vars(s) for s in res.steps],
                        sources=res.sources, checks=res.checks, model=res.model, duration_ms=res.duration_ms,
                        sig=guard.sign_turn(res.answer) if res.status == "ok" else None)


@router.post("/chat", response_model=ChatResponse, tags=["Agen"],
             dependencies=[Depends(security.chat_rate_limit)])
def chat(req: ChatRequest) -> ChatResponse:
    """Tanya SIAGA NUSA: Gemini memilih tool data/panduan, lalu menjawab dengan label sumber.

    Stateless: klien mengirim ulang `history`. Hemat kuota Gemini gratis:
    1. pertanyaan pembuka yang sama dijawab dari cache selama `AGENT_CACHE_TTL_S` detik;
    2. model kena 429 → pindah ke `GEMINI_FALLBACK_MODELS`;
    3. semua model habis, kunci kosong, atau batas harian `AGENT_DAILY_LIMIT` tercapai → mode hemat
       tanpa LLM (api/agent/fallback.py).
    Batas: 500 karakter, `AGENT_RATE_PER_MIN` pertanyaan per menit per IP, `AGENT_MAX_ROUNDS` putaran tool.
    """
    from api.agent import core, fallback

    key = _cache_key(req)
    hit = _answer_cache.get(key) if key else None
    if hit and time.monotonic() - hit[0] < settings.agent_cache_ttl_s:
        return hit[1].model_copy(update={"status": "cached", "duration_ms": 0})

    history = [t.model_dump() for t in req.history]
    off = None if settings.gemini_api_key else "off"
    if not off and settings.agent_daily_limit and _agent_daily_used() >= settings.agent_daily_limit:
        off = "limit"  # rem biaya/kuota: publik tidak bisa menghabiskan kuota Gemini
    if off:
        res = fallback.answer(req.message, reason=off) if core.guard.check_input(req.message).ok \
            else core.run(req.message, history)
    else:
        try:
            res = core.run(req.message, history)
        except core.QuotaExhausted:
            res = fallback.answer(req.message, reason="quota")
        except Exception as exc:  # error Gemini tak terduga: pengguna tetap dapat jawaban dari data
            log.exception("agen gagal, pindah ke mode hemat")
            res = fallback.answer(req.message, reason="error")
            _log_agent(req.message, res, f"{type(exc).__name__}: {str(exc)[:300]}")
            return _respond(res)
    _log_agent(req.message, res)
    out = _respond(res)
    if key and res.status == "ok":
        _answer_cache[key] = (time.monotonic(), out)
        if len(_answer_cache) > 500:  # cegah tumbuh tanpa batas
            _answer_cache.pop(next(iter(_answer_cache)))
    return out


# ---------------------------------------------------------------------------
# Admin (X-API-Key)
# ---------------------------------------------------------------------------
@router.post("/admin/refresh", status_code=202, tags=["Admin"], dependencies=[Depends(security.require_admin)])
def refresh(background: BackgroundTasks, full: bool = False) -> dict:
    """Jalankan pipeline di latar belakang. Default: snapshot + prakiraan; `full=true`: semua job."""
    from pipeline.run import main as run_pipeline

    jobs = ["all"] if full else ["sync", "raw", "forecasts", "rivers", "views"]
    background.add_task(run_pipeline, jobs)
    background.add_task(clear_caches)  # data baru langsung terlihat
    return {"accepted": True, "jobs": jobs, "at": datetime.now(ZoneInfo("Asia/Jakarta")).isoformat()}


app.include_router(router)

# Dasbor statis (harus dipasang terakhir supaya tidak menutupi /api).
# Berlaku juga di Docker (satu container menyajikan API + dasbor).
if settings.serve_web:
    app.mount("/", StaticFiles(directory=REPO_ROOT / "web", html=True), name="web")
