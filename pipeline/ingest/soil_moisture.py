"""Kelembapan tanah ERA5-Land lewat Open-Meteo Archive · soil moisture.

Dipakai Model B (peluang banjir): tanah yang sudah jenuh membuat hujan sedang pun bisa
menggenang, sedangkan tanah kering masih menyerap. Hujan 72 jam di indeks risiko v1
hanya menangkap sebagian dari kondisi ini.

- Grid ERA5-Land ±9 km (lebih rapat dari ERA5 ±25 km). Data tertinggal ±5 hari dari
  hari ini, sama seperti ERA5, jadi fitur model harus memakai nilai yang sudah tersedia
  saat prediksi dibuat.
- Variabel ini hanya ada per jam, jadi ditarik per jam (zona Asia/Jakarta untuk semua
  kota, sama dengan arsip ERA5 yang sudah ada) lalu dirata-rata per hari di
  `pipeline.transform.soil_moisture`.
- Satuan m³/m³ (fraksi volume air dalam tanah). Tiga lapisan: 0–7, 7–28, 28–100 cm.
- Riwayat ditarik per tahun ke `data/raw/open-meteo/soil_moisture_<tahun>.json`.
  Tahun lampau yang sudah ada dilewati; tahun berjalan ditarik ulang. Jawaban 429
  (kuota per menit) ditunggu sampai jendelanya lewat.

    python -m pipeline.ingest.soil_moisture --start 2017
"""

import argparse
import json
import logging
import sys
import time
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from pipeline.ingest.http import make_session
from pipeline.ingest.openmeteo import ARCHIVE_URL
from pipeline.locations import PILOT_LOCATIONS, Location

log = logging.getLogger(__name__)

MODEL = "era5_land"
HOURLY = ("soil_moisture_0_to_7cm", "soil_moisture_7_to_28cm", "soil_moisture_28_to_100cm")
HISTORY_START_YEAR = 2017  # arsip PetaBencana (label Model B) praktis mulai 2017
RATE_LIMIT_WAIT_S = 65
FILE_PREFIX = "soil_moisture_"


def fetch_year(session, locations: tuple[Location, ...], start: date, end: date) -> list[dict]:
    """Respons per jam untuk semua lokasi, urutan sama dengan `locations`."""
    params = {
        "latitude": ",".join(str(loc.lat) for loc in locations),
        "longitude": ",".join(str(loc.lon) for loc in locations),
        "start_date": f"{start}",
        "end_date": f"{end}",
        "hourly": ",".join(HOURLY),
        "models": MODEL,
        "timezone": "Asia/Jakarta",
    }
    for _attempt in range(4):
        resp = session.get(ARCHIVE_URL, params=params, timeout=300)
        if resp.status_code != 429:
            break
        log.info("soil_moisture: kuota per menit habis, menunggu %d detik", RATE_LIMIT_WAIT_S)
        time.sleep(RATE_LIMIT_WAIT_S)
    resp.raise_for_status()
    payload = resp.json()
    items = payload if isinstance(payload, list) else [payload]
    if len(items) != len(locations):
        raise ValueError(f"soil_moisture: {len(items)} lokasi, diharapkan {len(locations)}")
    return items


def backfill(session, locations: tuple[Location, ...], dest_dir: Path, today: date,
             start_year: int = HISTORY_START_YEAR) -> list[Path]:
    dest_dir.mkdir(parents=True, exist_ok=True)
    written = []
    for year in range(start_year, today.year + 1):
        path = dest_dir / f"{FILE_PREFIX}{year}.json"
        if path.exists() and year < today.year:
            continue
        end = date(year, 12, 31) if year < today.year else today
        items = fetch_year(session, locations, date(year, 1, 1), end)
        path.write_text(json.dumps(items), encoding="utf-8")
        log.info("soil_moisture: %s ditulis", path.name)
        written.append(path)
    return written


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Backfill kelembapan tanah ERA5-Land per tahun")
    parser.add_argument("--start", type=int, default=HISTORY_START_YEAR, help="tahun awal")
    parser.add_argument("--out", type=Path, default=Path("data/raw/open-meteo"))
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    # ERA5-Land tertinggal ±5 hari; hari yang belum ada dikembalikan sebagai null.
    today = datetime.now(ZoneInfo("Asia/Jakarta")).date() - timedelta(days=1)
    written = backfill(make_session(), PILOT_LOCATIONS, args.out, today, args.start)
    print(f"{len(written)} file ditulis ke {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
