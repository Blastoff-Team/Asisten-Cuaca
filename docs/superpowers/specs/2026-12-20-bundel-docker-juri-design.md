# Desain · Bundel Docker untuk juri (#34)

Tanggal: 20 Desember 2026 · Penanggung jawab: Deki · Branch: `feat/34-docker-api-bersama` → PR ke `development`

## Maksud

Juri final project menilai SIAGA NUSA dengan cara: clone repo, `docker compose up`, buka `http://localhost:8010`.
Aplikasi harus langsung jalan seperti yang dilihat warga (dasbor + agen Tanya), tanpa build dan tanpa
konfigurasi selain kunci Gemini (opsional). Ini memenuhi kriteria rubrik "`docker compose up` dari clean clone"
(tabel "Peta kriteria" di README).

## Tujuan

- `docker compose up -d` dari clean clone, tanpa `.env`, sampai dasbor terisi data. Tidak ada langkah manual lain.
- Jalan native di Linux/Windows (amd64) dan Mac M-series (arm64).
- Image kustom sudah jadi di GHCR, jadi juri hanya pull (tanpa memasang dependensi ML).
- Kunci Gemini diisi juri di `.env` (satu baris). Tanpa kunci, agen jalan di mode hemat.
- Tidak ada kunci rahasia di repo, image, atau log.

## Bukan tujuan

- **API bersama** dari isi #34 (anggota mencoba agen tanpa berbagi `.env`): di-drop karena waktu. Lingkup #34 diperbarui di PR.
- **MLflow** tidak ikut bundel. Juri hanya melihat app yang menghadap pengguna. Bukti eksperimen = `docs/eksperimen-mlflow.md`;
  MLOps tetap dijalankan dari clone repo seperti sekarang.
- Deploy publik (Vercel/Supabase/Qdrant Cloud, `neon/`, `sql/supabase_cron.sql`) tidak disentuh.
- **Provider LLM lain** (mis. OpenRouter): tetap butuh kunci, jadi tidak menolong juri tanpa kunci, dan loop agen
  (`api/agent/core.py`) terikat tipe SDK Gemini. Juri tanpa kunci memakai mode hemat; kunci Gemini khusus juri diberikan lewat jalur privat.

## Anti-tujuan (gagal walau "jalan")

- Juri harus build image sendiri, atau build gagal di mesin mereka.
- Kunci Gemini atau kunci lain masuk ke image public, repo, atau log.
- `.env` pengembangan anggota tim (yang berisi `DATABASE_URL=localhost:5434`) ikut masuk container dan membuat app gagal konek.

## Pendekatan yang dipertimbangkan

| Pendekatan | Untung | Rugi | Keputusan |
|---|---|---|---|
| **A. GitHub Actions build multi-arch → GHCR** | Juri hanya pull; image selalu sesuai kode; tidak bergantung laptop siapa pun | Build arm64 lewat QEMU lambat; package GHCR harus dibuat public sekali | **Dipilih** |
| B. Build + push manual dari laptop | Tanpa workflow | Image bisa ketinggalan kode; butuh izin tulis package | Ditolak |
| C. Compose build dari source | Paling sedikit kerja | Juri menunggu build ±10 menit, risiko gagal di mesin juri | Ditolak |

Database: `postgis/postgis` hanya tersedia amd64 (dicek `docker manifest inspect`, 20 Des 2026), sehingga di Mac M-series
berjalan lewat emulasi. **Dipilih `imresamu/postgis:16-3.5`** (amd64 + arm64, dari maintainer docker-postgis).
PostGIS memang dipakai (`GEOMETRY` di `sql/schema.sql:141`, `:209`), jadi `postgres:16` polos tidak bisa.

## Keputusan yang sudah diambil

- 3 image: kustom `ghcr.io/blastoff-team/siaga-nusa`, `imresamu/postgis:16-3.5`, `qdrant/qdrant` (tag di-pin).
- Image kustom dipakai 2 service: `app` (uvicorn) dan `scheduler` (`python -m pipeline.scheduler`).
- nginx dibuang: FastAPI menyajikan `web/` sendiri (`SERVE_WEB=true`, `api/main.py:716`) dan sudah punya Basic auth
  (`api/main.py:106`).
- Rahasia lewat interpolasi `${VAR:-}` di `environment:`, bukan `env_file:`.
- Satu package GHCR, beberapa tag: `latest` (dari `main`), `development` (dari `development`), tag rilis, `sha-<pendek>`.
- Default compose `latest` sampai tim menyetujui tag rilis untuk juri; saat itu default diganti ke tag tersebut.
- Lingkungan uji tim jalan di **Coolify** memakai `docker-compose.yml` yang sama dengan env `SIAGA_TAG=development`
  (Coolify hanya pull, tidak build). Tidak ada file compose kedua.
- Job harian dijalankan sebelum RAG saat mulai, dan dicoba ulang dengan jeda 1/2/4/8 menit kalau gagal.
- Spek laptop juri mengikuti bagian Kebutuhan minimum di README.
- **Kunci Gemini untuk juri:** satu kunci khusus (dibuat baru di Google AI Studio, bukan kunci pribadi anggota tim),
  diberikan lewat jalur privat (email atau form pengumpulan), tidak pernah ditulis di repo, image, atau issue/PR.
  Juri menaruhnya di `.env` sebagai `GEMINI_API_KEY=...`. Kunci dicabut setelah penilaian selesai.
  Pengaman pemakaian: `AGENT_DAILY_LIMIT` (default 300 pertanyaan ber-LLM per 24 jam) dihitung dari `agent_logs` di DB
  masing-masing juri, jadi batas ini berlaku per mesin juri, bukan total. Batas total yang sebenarnya adalah kuota
  harian gratis kunci itu sendiri; kalau habis, agen otomatis pindah ke mode hemat tanpa error.

## Desain

### `docker-compose.yml` (baru, root repo)

| Service | Image | Isi |
|---|---|---|
| `db` | `imresamu/postgis:16-3.5` | user/password/db `siaga`/`siaga`/`siaga_nusa` (port tidak dibuka ke host), volume `pgdata`, healthcheck `pg_isready` |
| `qdrant` | `qdrant/qdrant:<versi di-pin>` | volume `qdrant`, port tidak dibuka, healthcheck TCP ke 6333 |
| `scheduler` | kustom | `command: python -m pipeline.scheduler`, `depends_on` db+qdrant sehat |
| `app` | kustom | `uvicorn api.main:app --host 0.0.0.0 --port 8010`, `ports: 8010:8010`, healthcheck `/health` |

Dua service kustom berbagi blok `x-app` (anchor YAML):
- `image: ghcr.io/blastoff-team/siaga-nusa:${SIAGA_TAG:-latest}` (diganti ke tag rilis pilihan tim saat rilis; Coolify mengisi `SIAGA_TAG=development`), **tanpa `build:`** (keputusan pembangun): kalau ada
  `build:`, pull yang gagal (mis. package masih private) diam-diam berubah jadi build di mesin juri. Cadangan build
  ditulis di README sebagai satu perintah `docker build -f docker/Dockerfile -t ghcr.io/blastoff-team/siaga-nusa:<tag di compose> .`.
- `environment:` `DATABASE_URL` (ke `db`), `QDRANT_URL=http://qdrant:6333`, `KNOWLEDGE_DIR=/app/data/panduan`,
  `GEMINI_API_KEY: ${GEMINI_API_KEY:-}`, `API_KEY: ${API_KEY:-}`, `BASIC_AUTH_PASSWORD: ${BASIC_AUTH_PASSWORD:-}`.
- volume `appdata:/app/data` (PDF panduan + cache model embedding fastembed, diunduh sekali, dipakai kedua container).
- `restart: unless-stopped`.

Pengisian data memakai alur yang sudah ada di `pipeline/scheduler.py` (DB kosong terisi dari API sumber, tanpa seed data,
karena repo dan image public dan data mentah tidak boleh ikut). Model A memakai salinan `models/` karena MLflow tidak ada
(`pipeline/predict.py`, jatuh cepat: retry 1, timeout 10 detik). Dua perubahan kecil di `pipeline/scheduler.py`:

1. **Urutan saat mulai:** per jam → peringatan → **harian + prediksi** → RAG. Panel prediksi, sungai, dan riwayat tidak
   lagi menunggu unduhan PDF dan model embedding.
2. **Coba ulang job harian yang gagal** (saat mulai maupun jadwal 05.30): jeda 1, 2, 4, lalu 8 menit (total 15 menit).
   Kalau keempatnya gagal, berhenti dan menunggu jadwal biasa. Coba ulang dijadwalkan sebagai job APScheduler satu kali
   (bukan `sleep`), supaya job per jam dan peringatan dini tetap jalan selama menunggu. `run.main` mengembalikan kode
   bukan nol kalau ada job yang gagal; seluruh daftar harian dijalankan ulang (aman, semua job idempotent dan
   `history` hanya menyusul hari yang belum ada). Diuji dengan unit test (urutan jeda, berhenti setelah 4 kali,
   tidak dijadwalkan kalau sukses).

### `docker/backend.Dockerfile` (ubah, ganti nama jadi `docker/Dockerfile`)

- `EXTRAS` default `[local,ml]`: `local` untuk fastembed + apscheduler, `ml` untuk memuat Model A.
- `COPY web ./web` (sekarang tidak disalin karena dulu nginx yang menyajikan).
- `SERVE_WEB=true`, `EXPOSE 8010`, `CMD` uvicorn `--host 0.0.0.0 --port 8010`.
- `/app/data` tetap milik user `siaga` (volume bernama mewarisi kepemilikan ini).

### `.github/workflows/image.yml` (baru)

- Pemicu: push ke `main` dan `development` (filter path: `api/`, `pipeline/`, `web/`, `sql/`, `models/`, `docker/`,
  `pyproject.toml`), push tag `v*`, plus `workflow_dispatch`.
- `docker/setup-qemu-action` + `setup-buildx-action` + `login-action` (GHCR, `GITHUB_TOKEN`) + `metadata-action` + `build-push-action`.
- Platform: `main` dan tag rilis `linux/amd64,linux/arm64` (juri bisa memakai Mac M-series); `development` hanya
  `linux/amd64` supaya cepat (server Coolify amd64). Cache `type=gha`.
- Tag image: `latest` dari `main`, `development` dari `development`, nama tag git apa adanya untuk rilis (mis. `v1.0`,
  nama final dipilih tim), dan `sha-<pendek>` untuk semuanya.
- Redeploy Coolify setelah workflow `development` hijau: manual dulu (webhook Coolify bukan lingkup PR ini).
- Rilis untuk juri (setelah tim menyetujui nama tag): ubah default `SIAGA_TAG` di compose ke tag itu, merge ke `main`, buat tag git yang sama di commit itu,
  tunggu workflow hijau, lalu uji pull dari clone baru. Image versi yang sudah dirilis tidak berubah walau `main` terus
  bergerak.
- `permissions: contents: read, packages: write`.

### Dihapus

`docker/frontend.Dockerfile`, `docker/frontend-auth.sh`, `docker/nginx.conf.template`.

### README

Bagian "Menjalankan": untuk juri tiga langkah (clone, opsional `.env` berisi `GEMINI_API_KEY=...` dari kunci yang
dikirim tim lewat jalur privat, `docker compose up -d`), apa yang terjadi tanpa kunci (mode hemat),
waktu tunggu pengisian data pertama, cara cek halaman Status, dan perintah `docker build` sebagai cadangan.
Ditambah bagian **Kebutuhan minimum** (sudah ditulis lebih dulu di README, angka RAM/disk diverifikasi saat uji dan
disesuaikan kalau ternyata kurang).
Tabel service dan baris rubrik "`docker compose up` dari clean clone" diperbarui. `.env.example` diberi catatan bahwa
compose hanya membaca `GEMINI_API_KEY`, `API_KEY`, `BASIC_AUTH_PASSWORD`.

## Batasan dan risiko

- Package GHCR baru defaultnya private: admin organisasi Blastoff-Team harus mengubahnya ke public sekali, kalau tidak juri kena `unauthorized`.
- Waktu pengisian pertama belum diukur (ERA5 sejak 2017 untuk 8 kota, unduh PDF, model embedding ±470 MB). Dasbor kosong sebentar.
- Open-Meteo bisa membatasi request; job yang gagal tidak menghentikan job lain, data historis bisa bolong sampai jadwal berikutnya.
- `client_ip` percaya header `X-Real-IP` (`api/security.py:38`). Aman untuk bundel lokal juri; kalau bundel ini dipakai
  sebagai server publik, perlu reverse proxy yang menimpa header itu.
- `mlflow==3.18.0` + `xgboost` di arm64 Python 3.13 belum dicoba.
- Penyimpanan GHCR: package public gratis tanpa batas penyimpanan, jadi menumpuk tag `sha-*` tidak masalah.
- Tag `development` hanya amd64: anggota tim dengan Mac M-series yang menjalankan `SIAGA_TAG=development` lokal
  akan gagal pull; mereka memakai `latest` atau build lokal.
- Deploy Coolify bersifat publik: periksa apakah proxy Coolify (Traefik) menimpa header `X-Real-IP` sebelum batas per IP
  diandalkan, dan pertimbangkan `BASIC_AUTH_PASSWORD`.
- Coba ulang berhenti setelah 15 menit; gangguan sumber data yang lebih lama tetap membuat panel kosong sampai 05.30 berikutnya.
- `app` dan `scheduler` bisa mengunduh model fastembed ke volume yang sama bersamaan pada run pertama
  (diterima: `app` baru memuat model saat ada pertanyaan yang memakai RAG).

## Diserahkan ke pembangun

- Versi Qdrant yang di-pin (terbaru stabil saat dikerjakan).
- Detail healthcheck (Qdrant: TCP via bash `/dev/tcp`, image Qdrant tidak membawa curl).
- Uji: `docker compose config`, build lokal, `docker compose up` dari clone baru di folder terpisah, cek `/health`,
  halaman Status, satu pertanyaan agen mode hemat; catat waktu pengisian pertama dan puncak RAM (`docker stats`) di PR,
  lalu sesuaikan Kebutuhan minimum di README kalau perlu.
