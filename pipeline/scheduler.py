"""Penjadwal pipeline (plan §8: APScheduler) · menjaga dasbor dan agen tetap memakai data hari ini.

    python -m pipeline.scheduler          # jalan terus; di Docker: service `scheduler`

Dua kelompok job, keduanya memanggil `pipeline.run.main` (job yang sama dengan CLI, tercatat
di ingest_runs sehingga terlihat di halaman Status):

  15 menit                 alerts (peringatan dini cuaca BMKG, nowcast CAP)
  per jam  (menit ke-5)    snapshot → raw → forecasts → views
                           Prakiraan BMKG + Open-Meteo diambil langsung, tanpa git.
  harian   (05.30 WIB)     history → floods → rivers → archive → views → predict
                           ERA5 tertinggal ±5 hari dan GloFAS/Previous Runs berubah harian,
                           jadi cukup sekali. `predict` butuh server MLflow (Model A @champion).

Saat mulai: job per jam dan peringatan dini langsung dijalankan sekali, lalu job harian kalau
prediksi Model A untuk besok belum ada (mis. laptop baru dinyalakan siang hari), baru koleksi RAG
dibangun kalau masih kosong (unduh PDF + model embedding paling lama, jadi panel data tidak
menunggunya). Karena itu clean clone cukup `docker compose up`: DB kosong terisi dari API sumber,
PDF panduan diunduh, dan Model A memakai salinan champion di `models/`.
Job harian yang gagal (mis. sumber data menolak sementara) dicoba lagi setelah 1, 2, 4, lalu 8 menit,
sebagai job satu kali, jadi job lain tetap jalan selama menunggu; setelah itu menunggu jadwal 05.30.
Satu job tidak pernah berjalan dobel (max_instances=1); jadwal yang terlewat saat mesin
tidur dijalankan sekali saja begitu bangun (coalesce + misfire_grace_time).
"""

import logging
import sys
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import text

from pipeline import db, run

log = logging.getLogger("scheduler")
TZ = ZoneInfo("Asia/Jakarta")

HOURLY = ["snapshot", "raw", "forecasts", "views"]
DAILY = ["history", "floods", "rivers", "archive", "views", "predict"]


def hourly() -> int:
    # Hanya snapshot 2 hari terakhir yang dibaca: cukup untuk menutup jeda, tetap cepat walau arsip tumbuh.
    return run.main([*HOURLY, "--since-days", "2"])


def alerts() -> int:
    return run.main(["alerts"])


def daily() -> int:
    return run.main(DAILY)


RETRY_DELAYS_MIN = (1, 2, 4, 8)  # total 15 menit, lalu menunggu jadwal biasa


def daily_with_retry(sched, attempt: int = 0) -> int:
    """Job harian; kalau ada job yang gagal, jadwalkan satu percobaan lagi dengan jeda bertambah.

    Seluruh daftar harian dijalankan ulang: aman karena semua job idempotent.
    """
    from apscheduler.triggers.date import DateTrigger

    code = daily()
    if code == 0:
        return code
    if attempt >= len(RETRY_DELAYS_MIN):
        log.error("job harian tetap gagal setelah %d percobaan ulang; menunggu jadwal 05.30", attempt)
        return code
    minutes = RETRY_DELAYS_MIN[attempt]
    log.warning("job harian gagal, dicoba lagi dalam %d menit (percobaan %d/%d)",
                minutes, attempt + 1, len(RETRY_DELAYS_MIN))
    sched.add_job(daily_with_retry, DateTrigger(run_date=datetime.now(TZ) + timedelta(minutes=minutes), timezone=TZ),
                  args=[sched, attempt + 1], id="daily-retry", replace_existing=True,
                  misfire_grace_time=None)  # tetap jalan walau RAG saat mulai lebih lama dari jedanya
    return code


def prediction_ready_for_tomorrow() -> bool:
    tomorrow = (datetime.now(TZ) + timedelta(days=1)).date()
    try:
        with db.engine.connect() as conn:
            latest = conn.execute(text("SELECT MAX(target_date) FROM rain_predictions")).scalar()
    except Exception:  # tabel belum ada: anggap belum siap
        return False
    return latest is not None and latest >= tomorrow


def ensure_knowledge() -> int:
    """Clean clone: koleksi RAG kosong → unduh PDF panduan + bangun koleksi Qdrant sekali.

    Koleksi yang sudah berisi tidak disentuh (membangun ulang butuh ±beberapa menit CPU)."""
    from pipeline import knowledge

    if knowledge.collection_ready():
        return 0
    log.info("koleksi RAG kosong: mengunduh PDF panduan dan membangun koleksi Qdrant")
    return run.main(["knowledge"])


def build_scheduler():
    from apscheduler.schedulers.blocking import BlockingScheduler
    from apscheduler.triggers.cron import CronTrigger

    sched = BlockingScheduler(timezone=TZ, job_defaults={
        "coalesce": True, "max_instances": 1, "misfire_grace_time": 30 * 60})
    sched.add_job(hourly, CronTrigger(minute=5, timezone=TZ), id="hourly", name="prakiraan per jam")
    sched.add_job(daily_with_retry, CronTrigger(hour=5, minute=30, timezone=TZ), args=[sched], id="daily",
                  name="data harian + Model A")
    # Nowcast BMKG berlaku 1–3 jam, jadi diperiksa tiap 15 menit (RSS kecil; CAP hanya yang baru).
    sched.add_job(alerts, CronTrigger(minute="*/15", timezone=TZ), id="alerts", name="peringatan dini BMKG")
    return sched


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s  %(levelname)-7s %(name)s  %(message)s")
    db.init_db()
    sched = build_scheduler()
    log.info("mulai: menjalankan job per jam + peringatan dini sekali")
    hourly()
    alerts()
    if not prediction_ready_for_tomorrow():
        log.info("prediksi besok belum ada: menjalankan job harian sekarang")
        daily_with_retry(sched)
    ensure_knowledge()
    for job in sched.get_jobs():
        log.info("terjadwal: %-24s berikutnya %s", job.name, job.trigger.get_next_fire_time(None, datetime.now(TZ)))
    try:
        sched.start()
    except (KeyboardInterrupt, SystemExit):
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
