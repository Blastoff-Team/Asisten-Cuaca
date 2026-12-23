"""Hujan harian CHIRPS v2 (0,05°, ±5,5 km) lewat API ClimateSERV (NASA SERVIR) · rainfall.

Dipakai untuk **riset dan evaluasi** Model B, bukan untuk prediksi harian:

- Notebook 03 menyimpulkan batas indeks risiko ada di input hujan ERA5 (±25 km) yang
  meratakan hujan lokal (banjir 25 Feb 2020 hanya tercatat 10 mm). CHIRPS lima kali
  lebih rapat dan dikoreksi dengan data stasiun, jadi bisa menguji apakah input yang lebih
  tajam memang menaikkan skor model.
- CHIRPS final tertinggal **±3 bulan** (per 23 Des 2026 data terakhir 30 Sep 2026).
  Fitur yang tidak ada saat prediksi dibuat tidak boleh dipakai model produksi.
- Per kota diambil dua ringkasan dalam kotak ±0,1° (±11 km) di sekitar titik kota:
  rata-rata (`mean`) dan nilai sel tertinggi (`max`, menangkap hujan lokal deras).
- Sumber tanpa login: https://climateserv.servirglobal.net (datatype 0 = CHIRPS).
  IRI Data Library kini perlu login; ClimateSERV datatype IMERG kosong untuk 2025–2026.

    python -m pipeline.ingest.chirps --start 2017-01-01
"""

import argparse
import json
import logging
import sys
import time
from datetime import UTC, date, datetime
from pathlib import Path

from pipeline.ingest.http import make_session
from pipeline.locations import PILOT_LOCATIONS, Location

log = logging.getLogger(__name__)

URL = "https://climateserv.servirglobal.net/api"
DATATYPE_CHIRPS = 0
OPERATIONS = {"mean": 5, "max": 0}  # kode operationtype ClimateSERV
BOX_DEG = 0.1
POLL_S = 10
MAX_WAIT_S = 900


def box(loc: Location, deg: float = BOX_DEG) -> dict:
    w, e, s, n = loc.lon - deg, loc.lon + deg, loc.lat - deg, loc.lat + deg
    return {"type": "Polygon", "coordinates": [[[w, s], [e, s], [e, n], [w, n], [w, s]]]}


def request_params(loc: Location, op: str, start: date, end: date) -> dict[str, str]:
    return {
        "datatype": str(DATATYPE_CHIRPS),
        "begintime": f"{start:%m/%d/%Y}",
        "endtime": f"{end:%m/%d/%Y}",
        "intervaltype": "0",  # harian
        "operationtype": str(OPERATIONS[op]),
        "geometry": json.dumps(box(loc), separators=(",", ":")),
        "isZip_CurrentDataType": "false",
    }


def fetch(session, params: dict[str, str]) -> list[dict]:
    """Kirim permintaan, tunggu sampai selesai diproses server, kembalikan baris harian."""
    resp = session.get(f"{URL}/submitDataRequest/", params=params, timeout=60)
    resp.raise_for_status()
    job = resp.json()[0]
    waited = 0
    while waited < MAX_WAIT_S:
        time.sleep(POLL_S)
        waited += POLL_S
        progress = session.get(f"{URL}/getDataRequestProgress/", params={"id": job}, timeout=60).json()[0]
        if progress == -1:
            raise RuntimeError(f"chirps: permintaan {job} gagal di server")
        if progress >= 100:
            break
    else:
        raise TimeoutError(f"chirps: permintaan {job} belum selesai setelah {MAX_WAIT_S} detik")
    resp = session.get(f"{URL}/getDataFromRequest/", params={"id": job}, timeout=120)
    resp.raise_for_status()
    return resp.json()["data"]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Tarik hujan harian CHIRPS per kota pilot")
    parser.add_argument("--start", default="2017-01-01")
    parser.add_argument("--out", type=Path, default=Path("data/raw/chirps"))
    parser.add_argument("--refresh", action="store_true", help="tarik ulang file yang sudah ada")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")

    start, end = date.fromisoformat(args.start), datetime.now(UTC).date()
    args.out.mkdir(parents=True, exist_ok=True)
    session = make_session()
    failed = 0
    for loc in PILOT_LOCATIONS:
        for op in OPERATIONS:
            path = args.out / f"{loc.slug}_{op}.json"
            if path.exists() and not args.refresh:
                continue
            params = request_params(loc, op, start, end)
            try:
                rows = fetch(session, params)
            except Exception as exc:  # satu kota gagal tidak menghentikan kota lain
                print(f"{loc.slug} {op} FAIL {type(exc).__name__}: {exc}", file=sys.stderr)
                failed += 1
                continue
            record = {"source": "chirps-v2/climateserv", "location": loc.slug, "op": op, "params": params,
                      "fetched_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"), "data": rows}
            path.write_text(json.dumps(record), encoding="utf-8")
            last = rows[-1]["date"] if rows else "-"
            print(f"{loc.slug} {op}: {len(rows)} hari, terakhir {last}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
