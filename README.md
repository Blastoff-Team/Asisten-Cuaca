<div align="center">

<img src="assets/banner.svg" alt="SIAGA NUSA — Sistem Intelijen Agen Generatif untuk Analisis Cuaca dan Banjir Nusantara" width="100%"/>

<img src="https://img.shields.io/badge/Status-Dalam%20Pengembangan%20%C2%B7%20In%20Development-FF7A1A?style=for-the-badge" alt="Status"/> <img src="https://img.shields.io/badge/Final%20Project-Digital%20Skola%20%C3%97%20Microsoft%20Azure-1B2A6B?style=for-the-badge" alt="Final Project"/>

<img src="https://img.shields.io/badge/Agentic%20AI-D63384?style=flat-square" alt="Agentic AI"/> <img src="https://img.shields.io/badge/Weather%20%26%20Flood-0E7490?style=flat-square" alt="Weather & Flood"/> <img src="https://img.shields.io/badge/Bahasa%20Indonesia-CE1126?style=flat-square" alt="Bahasa Indonesia"/> <img src="https://img.shields.io/badge/Showcase-23%20Des%202026-FFB900?style=flat-square" alt="Showcase"/>

🇮🇩 Bahasa Indonesia &nbsp;·&nbsp; 🇬🇧 *English in italics*

</div>

---

<div align="justify">

## 🌧️ Tentang · *About*

**SIAGA NUSA** (*Sistem Intelijen Agen Generatif untuk Analisis Cuaca dan Banjir Nusantara*) adalah agen AI berbasis web yang membantu warga memahami cuaca dan risiko banjir. Agen menjawab dalam bahasa sehari-hari **hanya dari data**: prakiraan resmi dan model cuaca, prediksi model SIAGA NUSA, debit sungai, laporan warga, dan glosarium. Setiap informasi selalu disertai label sumber dan waktunya.<br>
*SIAGA NUSA (Generative Agent Intelligence System for Indonesian Weather and Flood Analysis) is a web-based AI agent that helps people understand the weather and flood risk. It answers in plain language **from data only**: official and model weather forecasts, SIAGA NUSA model predictions, river discharge, citizen reports, and a glossary. Every piece of information is labelled with its source and time.*

<blockquote>
<h3 align="center"><i>"Lebih Cepat Memahami. Lebih Siap Menghadapi."</i></h3>
<p align="center"><i>"Understand Faster. Be Better Prepared."</i></p>
</blockquote>

## ❓ Masalah · *The Problem*

> *Rabu sore, 4 November 2026, di Jakarta. Langit mendung, dan grup keluarga bertanya: "Nanti malam hujan lebat nggak? Kemarin Kemang banjir, besok bakal banjir lagi?" Lalu muncul pesan berantai: "BMKG: Jakarta siaga banjir besok, segera ungsikan barang!"*<br>
> *Wednesday afternoon, 4 November 2026, in Jakarta. The sky is overcast, and the family group chat asks: "Will it rain heavily tonight? Kemang flooded yesterday, will it flood again tomorrow?" Then a chain message appears: "BMKG: Jakarta on flood alert tomorrow, move your belongings now!"*

- **Prakiraan tersebar dan teknis.** Prakiraan per kelurahan ada di BMKG, prakiraan per jam ada di model cuaca global, dan debit sungai ada di GloFAS.<br>
  *Forecasts are scattered and technical. Per-village forecasts live at BMKG, hourly forecasts in global weather models, and river discharge in GloFAS.*
- **Prakiraan berubah tanpa jejak.** Aplikasi cuaca biasa tidak menunjukkan apa yang berubah sejak pembaruan sebelumnya.<br>
  *Forecasts change without a trace. Typical weather apps don't show what changed since the previous update.*
- **Laporan banjir warga cepat tapi belum terverifikasi**, sementara kabar palsu menyebar lebih cepat daripada data resmi.<br>
  *Citizen flood reports are fast but unverified, while false alerts spread faster than official data.*

## 💡 Solusi · *The Solution*

| Komponen · *Component* | Fungsi · *Purpose* |
|---|---|
| 🌦️ **Weather Monitoring & Change Tracking** | Memantau prakiraan kota pilot dan menunjukkan apa yang berubah dibanding pembaruan sebelumnya.<br>*Monitors forecasts for pilot cities and shows what changed since the previous update.* |
| 🌧️ **Model A — Rainfall Prediction** | Memprediksi peluang hujan **sedang–lebat (≥20 mm/hari)** esok hari, mengikuti kategori intensitas hujan BMKG.<br>*Predicts the probability of **moderate-to-heavy rain (≥20 mm/day)** tomorrow, following BMKG's rainfall intensity categories.* |
| 🌊 **Model B — Flood Occurrence Prediction** | Memprediksi peluang banjir per kecamatan Jabodetabek pada H+1, **bila lolos uji kelayakan data** di minggu ke-2.<br>*Predicts the probability of flooding per Jabodetabek district on the next day, **if it passes the data go/no-go gate** in week 2.* |
| 🤖 **SIAGA NUSA AI Agent** | Agen Gemini yang memilih tool sendiri, menjawab langsung, atau menolak, tanpa pernah mengarang angka.<br>*A Gemini agent that picks its own tools, answers directly, or declines, without ever inventing numbers.* |
| 🖥️ **Antarmuka · *Interface*** | Web (HTML/JS) yang disajikan FastAPI: Dasbor (cuaca di atas "garis air", laporan banjir di bawahnya), Peta cuaca (animasi hujan per jam + radar + laporan banjir), Status, serta halaman Tanya untuk mengobrol dengan agen.<br>*Web app (HTML/JS) served by FastAPI: Dashboard, Weather map (hourly rain animation + radar + flood reports), Status, and a dedicated Ask page.* |

### 🏷️ Setiap informasi berlabel sumber · *Every answer is source-labelled*

| Label | Artinya · *Meaning* |
|---|---|
| 🟢 **RESMI** · *Official* | Langsung dari data BMKG · *Straight from BMKG data* |
| 🔵 **DATA MODEL CUACA** · *Weather model data* | Open-Meteo / GloFAS. Berguna, tapi bukan pernyataan resmi · *Useful, but not an official statement* |
| 🤖 **PREDIKSI SIAGA NUSA** · *Prediction* | Keluaran Model A/B, selalu dengan peluang dan versi model · *Model A/B output, always with probability and model version* |
| 🟡 **LAPORAN WARGA** · *Citizen report* | Laporan PetaBencana, belum terverifikasi sampai ada konfirmasi silang · *PetaBencana reports, unverified until cross-confirmed* |
| 📘 **GLOSARIUM** · *Glossary* | Istilah cuaca dan panduan banjir · *Weather terms and flood guidance* |

## 🗺️ Cakupan · *Scope*

| Inti · *Core* | Tambahan, setelah live · *Extra, after go-live* |
|---|---|
| 🌦️ Prakiraan & perubahan prakiraan 8 kota pilot · *Forecasts & forecast changes for 8 pilot cities*<br>🌧️ Prediksi hujan sedang–lebat · *Moderate-to-heavy rain prediction*<br>🌊 Laporan banjir warga + debit sungai Jabodetabek · *Citizen flood reports + river discharge in Jabodetabek* | 📉 Anomali hujan · *Rainfall anomalies*<br>🟢 Peringatan dini cuaca BMKG · *BMKG weather warnings*<br>📝 Ringkasan harian · *Daily summary* |

**Kota pilot · *Pilot cities*:** Jakarta, Bogor, Bandung, Semarang, Yogyakarta, Surabaya, Medan, Makassar ([`pipeline/locations.py`](pipeline/locations.py)).

## 🛡️ Prinsip Keamanan · *Safety Principle*

> **"LLM tidak pernah memegang tombol sirene."**<br>
> *"The LLM never holds the siren button."*

Status siaga dan peringatan resmi **hanya** berasal dari data BMKG dan diputuskan oleh kode, bukan oleh model bahasa. Laporan warga dan pesan pengguna selalu diperlakukan sebagai data, bukan perintah, sehingga sistem tahan terhadap *prompt injection* seperti upaya menyebarkan peringatan banjir palsu.<br>
*Alert status and official warnings come **only** from BMKG data and are decided by code, never by the language model. Citizen reports and user messages are always treated as data, not instructions, so the system resists prompt injection such as attempts to spread fake flood warnings.*

**Pengamanan API** ([`api/security.py`](api/security.py), pola sesi 10: *dependency* `Depends(...)`). Dasbor boleh dibuka publik, jadi browser tidak memegang kunci apa pun; yang dijaga adalah yang mahal atau berbahaya:<br>
*API protection (session 10 pattern). The dashboard may be fully public, so the browser holds no key; protection targets what is costly or dangerous:*

| Lapisan · *Layer* | Berlaku untuk · *Applies to* | Atur di `.env` |
|---|---|---|
| Header `X-API-Key` wajib (`401` salah, `503` kalau belum diisi) | `/api/admin/*` | `API_KEY` |
| Batas request per IP (`429`); `X-API-Key` valid dibebaskan | semua `/api/*` | `API_RATE_PER_MIN` (120) |
| Batas pertanyaan per IP (`429`) | `/api/chat` | `AGENT_RATE_PER_MIN` (10) |
| Batas harian global pertanyaan ber-LLM, dihitung dari `agent_logs` (berlaku lintas instance Vercel); lewat batas → mode hemat tanpa LLM | `/api/chat` | `AGENT_DAILY_LIMIT` (300) |
| Login Basic untuk seluruh situs (opsional, tahap uji); `X-API-Key` valid juga lolos | semua halaman | `BASIC_AUTH_PASSWORD` |

Di Swagger (`/docs`) tombol **Authorize** menerima `X-API-Key`. Batas per IP disimpan di memori proses, jadi di Vercel sifatnya rem kasar per instance.<br>
*Swagger's **Authorize** button takes the `X-API-Key`. Per-IP limits live in process memory, so on Vercel they are a rough per-instance brake.*

## 🧰 Tech Stack

<div align="center">

<img src="https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python"/> <img src="https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI"/> <img src="https://img.shields.io/badge/Gemini%20API-8E75B2?style=for-the-badge&logo=googlegemini&logoColor=white" alt="Gemini API"/> <img src="https://img.shields.io/badge/PostgreSQL%20%2B%20PostGIS-336791?style=for-the-badge&logo=postgresql&logoColor=white" alt="PostgreSQL + PostGIS"/> <img src="https://img.shields.io/badge/Qdrant-DC244C?style=for-the-badge&logo=qdrant&logoColor=white" alt="Qdrant"/> <img src="https://img.shields.io/badge/scikit--learn%20%2F%20XGBoost-F7931E?style=for-the-badge&logo=scikitlearn&logoColor=white" alt="scikit-learn / XGBoost"/> <img src="https://img.shields.io/badge/MLflow-0194E2?style=for-the-badge&logo=mlflow&logoColor=white" alt="MLflow"/> <img src="https://img.shields.io/badge/pandas-150458?style=for-the-badge&logo=pandas&logoColor=white" alt="pandas"/> <img src="https://img.shields.io/badge/SQLAlchemy-D71F00?style=for-the-badge&logo=sqlalchemy&logoColor=white" alt="SQLAlchemy"/> <img src="https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white" alt="Docker"/> <img src="https://img.shields.io/badge/Azure%20VM-0078D4?style=for-the-badge&logo=data:image/svg%2bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCI%2BPHBhdGggZmlsbD0id2hpdGUiIGQ9Ik01LjQ4MyAyMS4zSDI0TDE0LjAyNSA0LjAxM2wtMy4wMzggOC4zNDcgNS44MzYgNi45MzhMNS40ODMgMjEuM3pNMTMuMjMgMi43TDYuMTA1IDguNjc3IDAgMTkuMjUzaDUuNTA1di4wMTRMMTMuMjMgMi43eiIvPjwvc3ZnPg%3D%3D" alt="Azure VM"/>

</div>

## 📡 Sumber Data · *Data Sources*

| Sumber · *Source* | Data | Lisensi · *License* |
|---|---|---|
| [BMKG](https://data.bmkg.go.id/) | Prakiraan cuaca per kelurahan, peringatan dini cuaca nowcast ([RSS/CAP](https://www.bmkg.go.id/alerts/nowcast/id)) · *Per-village forecasts, nowcast weather warnings (CAP)* | Wajib mencantumkan BMKG · *BMKG attribution required* |
| [Open-Meteo](https://open-meteo.com/) | Prakiraan per jam, historis ERA5, *historical forecast*, *previous runs*, debit sungai GloFAS · *Hourly forecasts, ERA5 history, historical forecasts, previous runs, GloFAS river discharge* | CC BY 4.0 |
| [PetaBencana.id](https://petabencana.id/) | Laporan banjir warga · *Citizen flood reports* | Atribusi · *Attribution* |
| [RainViewer](https://www.rainviewer.com/) | Lapisan radar hujan di peta (observasi, cakupan Indonesia terbatas) · *Rain radar map layer* | Atribusi · *Attribution* |
| [Esri](https://www.esri.com/) | Peta dasar Dark Gray · *Dark Gray basemap* | Atribusi · *Attribution* |
| BNPB, BMKG, BPBD DKI, Kemenkes, ESDM | 10 panduan kesiapsiagaan & definisi resmi (PDF) untuk RAG agen Tanya, daftar di [`pipeline/knowledge.py`](pipeline/knowledge.py). PDF tidak di-commit · *Preparedness guides for the agent's RAG; PDFs are not committed* | Hak cipta penerbit · *Publisher's copyright* |

## 🏗️ Arsitektur · *Architecture*

```mermaid
flowchart LR
    subgraph SRC[Sumber data]
        BMKG[BMKG<br/>prakiraan + peringatan CAP]
        OM[Open-Meteo<br/>ERA5 · Previous Runs · GloFAS]
        PB[PetaBencana<br/>laporan warga]
        PDF[PDF panduan<br/>BNPB · BMKG · BPBD]
    end
    SCH[scheduler<br/>APScheduler] -->|extract| SRC
    SCH -->|bersihkan + muat| PG[(PostgreSQL<br/>+ PostGIS)]
    SCH -->|e5 + BM25| QD[(Qdrant)]
    NB[notebook 03/04] -->|run + registrasi| MLF[MLflow<br/>siaganusa-hujan@champion]
    MLF -->|job predict 05.30| SCH
    API[FastAPI<br/>API + dasbor web] --> PG
    API --> AG[Agen Gemini<br/>10 tool read-only]
    AG -->|tool data| PG
    AG -->|search_preparedness_guide| QD
    U((Warga)) --> API
```

Agen tidak menjalankan *retrieve-then-answer* tetap. Gemini sendiri yang memilih tool mana (atau tidak ada) untuk setiap pertanyaan, maksimal 5 putaran, dan setiap langkahnya terlihat di "Lihat langkah agen".<br>
*The agent is not a fixed retrieve-then-answer chain: Gemini decides which tool (if any) to call, up to 5 rounds, and every step is shown in the UI.*

## 🚀 Menjalankan · *Running*

### Kebutuhan minimum · *Minimum requirements*

Untuk bundel Docker (`docker compose up`, [#34](https://github.com/AbdurraghibSS/Asisten-Cuaca/issues/34)):<br>
*For the Docker bundle:*

| Kebutuhan · *Requirement* | Minimum |
|---|---|
| Sistem operasi · *OS* | Windows 10/11 (WSL 2), macOS (Intel atau Apple Silicon M1+), atau Linux 64-bit · *amd64 or arm64* |
| Docker | Docker Desktop 4.x, atau Docker Engine + Docker Compose v2 (`docker compose`, bukan `docker-compose`) |
| RAM untuk Docker · *RAM for Docker* | 4 GB (atur di Docker Desktop → Settings → Resources); laptop 8 GB · *4 GB allocated to Docker; 8 GB laptop* |
| CPU | 2 core |
| Ruang disk kosong · *Free disk* | 10 GB (image, model embedding, data) |
| Internet | Wajib saat pertama menyala: mengunduh image, data BMKG/Open-Meteo/PetaBencana, PDF panduan, dan model embedding · *Required on first start* |
| Port | `8010` tidak sedang dipakai aplikasi lain · *Port 8010 free* |
| Kunci Gemini · *Gemini key* | Opsional. Tanpa kunci, agen Tanya jalan di mode hemat (tanpa LLM) · *Optional; without it the agent runs in no-LLM mode* |

### Dari clean clone (juri) · *From a clean clone (judges)*

```bash
git clone https://github.com/Blastoff-Team/Asisten-Cuaca.git && cd Asisten-Cuaca
cp .env.docker.example .env      # opsional: isi GEMINI_API_KEY dengan kunci yang dikirim tim lewat jalur privat
docker compose up -d
```

Buka **http://localhost:8010**. Image aplikasi sudah jadi di GHCR, jadi tidak ada build di laptop Anda. Saat pertama menyala, container `scheduler` mengisi database dari BMKG, Open-Meteo, dan PetaBencana, lalu mengunduh PDF panduan dan membangun RAG: prakiraan, peringatan, laporan banjir, dan debit sungai muncul dalam ±2 menit; prediksi Model A, riwayat hujan, dan RAG agen menyusul setelah arsip prakiraan sejak 2024 selesai diunduh, biasanya 20–40 menit tergantung kecepatan Open-Meteo (uji 20 Des 2026: ±38 menit). Dasbor sudah bisa dibuka sejak menit pertama; panel yang datanya belum ada tampil kosong. Tautan **Info teknis data** di bagian bawah dasbor (`#status`) menunjukkan job yang sudah selesai. Job harian yang gagal karena sumber data menolak sementara dicoba lagi otomatis (1, 2, 4, lalu 8 menit), hanya untuk job yang gagal. Tanpa `GEMINI_API_KEY`, agen Tanya tetap menjawab dari data dalam mode hemat (tanpa LLM).<br>
*Open http://localhost:8010. The app image is prebuilt on GHCR. On first start the `scheduler` container fills the database and builds the RAG collection; the "Info teknis data" link at the bottom of the dashboard shows progress. Without `GEMINI_API_KEY` the agent answers in no-LLM mode.*

| Container | Isi · *Contents* | Alamat · *Address* |
|---|---|---|
| `app` | FastAPI: dasbor `web/`, `/api`, `/api/chat` (agen), `/health`, `/docs` | **http://localhost:8010** |
| `scheduler` | Image yang sama, APScheduler ([`pipeline/scheduler.py`](pipeline/scheduler.py)): peringatan dini BMKG tiap 15 menit, prakiraan tiap jam (menit ke-5), data harian + prediksi Model A 05.30 WIB | — |
| `db` | PostgreSQL 16 + PostGIS (`imresamu/postgis`, amd64 + arm64) | hanya di jaringan Docker |
| `qdrant` | Vector DB Qdrant: potongan panduan resmi + embedding untuk RAG | hanya di jaringan Docker |

Perintah lain · *Other commands*:

```bash
docker compose logs -f scheduler                              # pantau pengisian data
docker compose restart scheduler                              # segarkan data: job per jam + peringatan (+ harian kalau prediksi besok belum ada)
docker compose exec scheduler python -m pipeline.run snapshot raw forecasts alerts history floods archive rivers views predict   # muat ulang penuh manual
docker compose down                                           # berhenti (data tetap di volume); tambah -v untuk menghapus data
SIAGA_TAG=development docker compose up -d                    # image branch development (amd64, dipakai Coolify)
docker build -f docker/Dockerfile -t ghcr.io/blastoff-team/siaga-nusa:latest .   # cadangan kalau pull dari GHCR gagal
```

Semua variabel yang dibaca bundel ada di [`.env.docker.example`](.env.docker.example) (semuanya opsional, kosong = default); variabel lain di `.env` diabaikan, jadi `.env` pengembangan dari [`.env.example`](.env.example) juga aman dipakai. MLflow tidak ikut bundel: Model A dimuat dari salinan champion di [`models/`](models/), dan eksperimennya dijalankan dari clone repo (lihat [`docs/eksperimen-mlflow.md`](docs/eksperimen-mlflow.md)).<br>
*The bundle reads only the variables listed in `.env.docker.example`. MLflow is not part of the bundle; Model A loads from the champion copy in `models/`.*

**Coolify:** pakai `docker-compose.yml` ini dengan environment `SIAGA_TAG=development` (Coolify hanya pull image, tidak build). Health check: path `/health`, port `8010` (`200` kalau database terjangkau, `503` kalau tidak; tidak terkena Basic auth). Isi variabel dari [`.env.docker.example`](.env.docker.example) di tab Environment Variables. Deploy ini publik, jadi isi `BASIC_AUTH_PASSWORD` dan pastikan proxy Coolify menimpa header `X-Real-IP` supaya batas per IP berlaku. Deploy otomatis: tiap push ke `development`, workflow `Image` memanggil webhook deploy Coolify setelah image terkirim (secret repo `COOLIFY_WEBHOOK` + `COOLIFY_TOKEN`; matikan Auto Deploy bawaan Coolify supaya tidak deploy sebelum image siap).<br>
*Coolify: same compose file with `SIAGA_TAG=development`; health check `/health` on port 8010.*

### Pengembangan · *Development*

Tanpa Docker, langsung dengan Python (butuh PostgreSQL + PostGIS dan Qdrant sendiri):<br>
*Without Docker (bring your own PostgreSQL + PostGIS and Qdrant):*

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev,local,ml]"
cp .env.example .env                       # isi DATABASE_URL dan QDRANT_URL; GEMINI_API_KEY opsional
pytest -q                                  # unit test, tanpa jaringan

python -m pipeline.run all                 # muat ulang penuh sekali (setelah itu scheduler yang menjaga data tetap segar)
python -m pipeline.run knowledge           # bangun ulang RAG (PDF yang belum ada diunduh dulu)
uvicorn api.main:app --reload --port 8010  # API + dasbor (hasil build di web/)
python scripts/uji_injeksi.py --seed-db    # uji prompt injection ke agen yang sedang jalan
```

Dasbor ditulis dengan Svelte + Vite di `frontend/`. Hasil build-nya masuk ke `web/` (tidak di-commit), jadi pada clone baru dasbor perlu dibangun sekali. Node 24 hanya dibutuhkan untuk ini; API, pipeline, tes Python, dan image Docker yang sudah jadi tidak membutuhkannya:<br>
*The dashboard is Svelte + Vite in `frontend/`, built into `web/` (not committed). Node 24 is only needed to build or change it:*

```bash
cd frontend
npm ci
npm run build                              # bangun ke web/, disajikan uvicorn di port 8010
npm run dev                                # atau mode pengembangan; /api diteruskan ke port 8010
npm test                                   # tes logika dasbor, tanpa browser
```

Snapshot prakiraan dikumpulkan otomatis oleh GitHub Actions tiap jam (dipicu fungsi terjadwal Neon, karena cron GitHub sendiri hanya jalan ±3 kali sehari) ([`snapshot.yml`](.github/workflows/snapshot.yml)) ke branch [`data-snapshots`](https://github.com/AbdurraghibSS/SIAGA-NUSA/tree/data-snapshots), karena BMKG tidak menyediakan arsip prakiraan. `pipeline.run sync` mengambil branch itu.<br>
*Forecast snapshots are collected by GitHub Actions hourly (triggered by a Neon scheduled function, since GitHub cron alone runs only ±3 times a day) into the `data-snapshots` branch, because BMKG keeps no forecast archive. `pipeline.run sync` pulls that branch.*

### ☁️ Deploy gratis tanpa kartu kredit · *Free deployment, no credit card*

| Bagian | Layanan | Isi |
|---|---|---|
| Dasbor + API + agen | **Vercel Hobby** (region `sin1`) | `api.main:app` sebagai satu Vercel Function ([`vercel.json`](vercel.json), `[tool.vercel]` di `pyproject.toml`); dasbor Svelte (`frontend/`) dibangun ke `web/` lalu disajikan CDN |
| PostGIS | **Neon Free** (Singapura, `ap-southeast-1`) | Dipindah dari Supabase dengan [`scripts/migrate_db.py`](scripts/migrate_db.py) lewat koneksi langsung (host tanpa `-pooler`). Vercel memakai host `-pooler` (NullPool, tanpa prepared statement). Database tidur saat tidak dipakai; jatah gratis 100 CU-jam/bulan menentukan seberapa sering job boleh jalan |
| RAG | **Qdrant Cloud Free** + Cloud Inference | Embedding `multilingual-e5-small` + `qdrant/bm25` dihitung server Qdrant, jadi API tidak memuat model (hybrid tetap 7/8 di top-3) |
| Penjadwal | **GitHub Actions**, dipicu **Neon Functions** | [`snapshot.yml`](.github/workflows/snapshot.yml) tiap jam (menit ke-17), [`alerts.yml`](.github/workflows/alerts.yml) tiap 30 menit (bukan 15, supaya jatah komputasi Neon cukup), [`daily.yml`](.github/workflows/daily.yml) 05.30 WIB (Model A dari salinan [`models/`](models/)). Cron GitHub sering melewatkan jadwal, jadi fungsi `jadwal` di [`neon/`](neon/) memanggil `workflow_dispatch` tepat waktu; `schedule:` GitHub tetap jadi cadangan. Saat ini jadwal produksi berjalan di repo SIAGA-NUSA; di repo tim ini workflow hanya dipicu manual sampai produksi dipindah ke sini |

Environment Vercel: `DATABASE_URL` (host Neon `-pooler`), `QDRANT_URL`, `QDRANT_API_KEY`, `QDRANT_CLOUD_INFERENCE=true`, `GEMINI_API_KEY`, dan opsional `BASIC_AUTH_PASSWORD` (login sederhana). Secret GitHub Actions: `DATABASE_URL` (koneksi langsung Neon, di `.env` bernama `DATABASE_URL_UNPOOLED`), `QDRANT_URL`, `QDRANT_API_KEY`. Pemicu jadwal: isi `GITHUB_DISPATCH_TOKEN` (fine-grained PAT, repo produksi saja, izin *Actions: read & write*) di `.env`, lalu `cd neon && npm ci && neon deploy --env ../.env`; `neon triggers list` untuk memantau, lihat [`neon/README.md`](neon/README.md). Skrip Supabase lama ([`sql/supabase_cron.sql`](sql/supabase_cron.sql), [`scripts/setup_supabase_cron.py`](scripts/setup_supabase_cron.py)) tidak dipakai lagi. Bundel Docker untuk menjalankan lokal (dan Coolify); eksperimen MLflow dijalankan dari clone repo.

### 🔁 Alur data · *Data flow*

| Job | Pola · *Pattern* | Isi · *What it does* |
|---|---|---|
| `sync` | Extract | `git fetch` + `git archive` branch `data-snapshots` → `data/snapshots/` |
| `alerts` | ETL (PostGIS) | Peringatan dini BMKG: RSS → dokumen CAP baru → `weather_alerts` dengan poligon; dicocokkan ke kota pilot dengan `ST_DWithin` 30 km. Tiap 15 menit · *BMKG nowcast warnings with polygons, matched to pilot cities spatially* |
| `snapshot` | Extract | Ambil BMKG + Open-Meteo langsung (kode yang sama dengan GitHub Actions), dipakai scheduler tanpa git · *Direct fetch used by the scheduler* |
| `raw` | ELT | Envelope JSON apa adanya → `raw_payloads` (`jsonb`), termasuk yang gagal · *Raw envelopes, failures included* |
| `forecasts` | ETL (pandas) | Ratakan JSON, konversi tipe & zona waktu, buang duplikat terbitan BMKG, nilai di luar rentang → `quarantine`. Nilai kosong tidak diisi tebakan · *Flatten, cast, dedupe, quarantine out-of-range values; missing values are never imputed* |
| `history` | ETL | Hujan harian ERA5 dari arsip + susul hari yang belum ada lewat API · *ERA5 daily backfill + incremental catch-up* |
| `floods` | ETL | Arsip PetaBencana bulan berjalan ditarik ulang, laporan latihan/uji/ledakan ditandai · *Refresh current month, flag drill/test/burst reports* |
| `archive` | ETL | Prakiraan yang terbit **sehari sebelumnya** dari 4 model (Open-Meteo Previous Runs) untuk fitur Model A · *Day-before forecasts from 4 models for Model A features* |
| `predict` | ML | Peluang hujan ≥20 mm besok per kota dari `siaganusa-hujan@champion` (MLflow) → `rain_predictions` · *Tomorrow's ≥20 mm rain probability from the champion model* |
| `predict_flood` | ML | Peluang ada laporan banjir besok per kota dari `siaganusa-banjir@champion` (MLflow) → `flood_predictions` · *Tomorrow's flood-report probability from Model B* |
| `rivers` | ETL | Debit sungai GloFAS per kota (riwayat 2010–sekarang + prakiraan 7 hari) · *GloFAS river discharge per city (2010–now + 7-day forecast)* |
| `views` | SQL | CTE, window function (`DENSE_RANK`, `SUM OVER`), `FILTER`, `CASE WHEN` di [`sql/views.sql`](sql/views.sql) |
| `knowledge` | RAG | PDF panduan → potongan 200 kata (tumpang tindih 40) → vektor dense `multilingual-e5-small` (384 dim) + sparse BM25, keduanya lokal (FastEmbed, tanpa kuota API) → Qdrant. Pencarian hybrid (RRF): 7/8 relevan di top-3 vs dense 5/8, BM25 6/8. Model dense diatur `EMBED_MODEL`/`EMBED_DIM` di `.env` (awalan e5 otomatis); setelah mengganti model, jalankan ulang job ini. PDF yang belum ada diunduh dari URL resmi; scheduler menjalankan job ini sekali saat koleksi masih kosong · *Hybrid dense + BM25 local embeddings in Qdrant; missing PDFs are downloaded; the scheduler builds the collection once when it is empty* |

Semua job idempotent (`ON CONFLICT`), dan setiap eksekusi tercatat di `ingest_runs` untuk halaman Status. Scheduler hanya membaca snapshot 2 hari terakhir (`--since-days 2`, ±2 detik per jam), dan `predict` menyimpan salinan model champion di `data/models/` sehingga tetap jalan walau MLflow mati.<br>
*All jobs are idempotent (`ON CONFLICT`), and every run is logged in `ingest_runs` for the Status page.*

📄 Penjelasan lengkap · *Full walkthrough*: [`docs/data-processing.md`](docs/data-processing.md)<br>
🔢 Dasar setiap ambang & bobot · *Where every threshold and weight comes from*: [`docs/dasar-angka.md`](docs/dasar-angka.md)<br>
🤖 Cara kerja AI-nya · *How the AI works*: [memilih tool](docs/agen-tool.md) · [RAG panduan resmi](docs/agen-rag.md) · [menjelaskan hasil prediksi](docs/agen-penjelasan-prediksi.md)

### 💬 Agen Tanya · *Ask agent*

`POST /api/chat` → Gemini (`gemini-3.8-flash`) memilih dari 10 tool read-only, maksimal 5 putaran, lalu menjawab dengan label sumber. Kodenya di [`api/agent/`](api/agent/).<br>
*Gemini picks from 10 read-only tools (max 5 rounds) and answers with source labels.*

| Tool | Data |
|---|---|
| `get_weather_forecast` | Open-Meteo 24 jam + prakiraan resmi BMKG per 3 jam, satu kota |
| `get_cities_overview` | Total hujan 24 jam di 8 kota |
| `get_rain_chance_tomorrow` | Model A: peluang hujan ≥20 mm besok |
| `get_flood_risk` | Indeks risiko banjir + komponennya |
| `get_river_conditions` | Debit sungai GloFAS |
| `get_flood_reports` | Laporan warga PetaBencana (Jabodetabek) |
| `get_rain_history` | Hujan ERA5 yang sudah terjadi |
| `get_official_warnings` | Peringatan dini cuaca resmi BMKG di sekitar kota, plus cek satu kecamatan (nasional) |
| `get_prediction_accuracy` | Ketepatan Model A: hasil uji + prediksi yang sudah bisa dicocokkan dengan kenyataan |
| `search_preparedness_guide` | Langkah inti banjir yang ditulis tetap dari buku saku BNPB ([`guides.py`](api/agent/guides.py)) + RAG: 10 panduan resmi (BNPB, BMKG, BPBD DKI, Kemenkes, ESDM) di Qdrant |

Pengaman · *Guardrails*: pola prompt injection ditolak sebelum memanggil Gemini (termasuk di riwayat percakapan), giliran agen di riwayat wajib bertanda tangan HMAC server (riwayat palsu dibuang), teks warga dibungkus `<data_warga>` dan tanda `< >`-nya dijinakkan, argumen tool divalidasi (kota di luar pilot → error terstruktur), tidak ada tool tulis/SQL bebas, setiap angka di jawaban dicocokkan dengan hasil tool, istilah Waspada/Siaga/Awas ditandai, peringatan BMKG yang masih berlaku selalu ditambahkan ke jawaban cuaca/risiko, jawaban darurat banjir wajib memuat langkah inti BNPB, batas 10 pertanyaan/menit/IP, dan setiap percakapan tercatat di `agent_logs`. Skrip uji serangan sungguhan: [`scripts/uji_injeksi.py`](scripts/uji_injeksi.py); dokumen hasilnya menyusul di [#28](https://github.com/AbdurraghibSS/Asisten-Cuaca/issues/28).

Hemat kuota Gemini gratis · *Free-tier quota*: (1) pertanyaan pembuka yang sama dijawab dari cache 10 menit; (2) model kena 429 (kuota) atau 503/504 (server ramai) → model itu diistirahatkan, pindah ke `gemini-3.6-flash` lalu `gemini-3.5-flash-lite`; (3) semua model habis atau kunci kosong → **mode hemat** tanpa LLM ([`api/agent/fallback.py`](api/agent/fallback.py)): maksud pertanyaan dikenali dengan kata kunci, tool yang sama dipanggil, jawaban dari template. Embedding RAG lokal, jadi pencarian panduan tidak pernah memakai kuota.

## ✅ Peta kriteria final project · *Rubric map*

| Kriteria · *Criterion* | Bukti · *Evidence* |
|---|---|
| Ingestion, cleaning, storage otomatis end-to-end | `scheduler` (15 menit / per jam / harian) + GitHub Actions dipicu pg_cron; job idempotent, tercatat di `ingest_runs` dan halaman Status. [`docs/data-processing.md`](docs/data-processing.md) |
| Model dilatih, jadi artefak, dievaluasi dengan split yang benar, dipakai app | Split waktu latih/validasi/uji, PR-AUC/F1/Brier + bootstrap. Model A `@champion` dipanggil job `predict` → `/api/rain-outlook`, dasbor, dan tool agen. [`notebooks/04`](notebooks/04_model_a_hujan.ipynb) |
| Agen memutuskan kapan retrieval, jawaban grounded dengan sumber | Gemini function calling memilih dari 10 tool; RAG hanya salah satu tool. Jawaban membawa label sumber, judul, penerbit, dan halaman panduan |
| `docker compose up` dari clean clone | [`docker-compose.yml`](docker-compose.yml): image aplikasi dari GHCR ([`image.yml`](.github/workflows/image.yml)) + PostGIS + Qdrant; scheduler mengisi data sendiri. Lihat [Dari clean clone](#dari-clean-clone-juri--from-a-clean-clone-judges) |
| Live di URL publik | Vercel + Neon + Qdrant Cloud, lihat [Deploy](#%EF%B8%8F-deploy-gratis-tanpa-kartu-kredit--free-deployment-no-credit-card) |
| Banyak run MLflow + model terbaik diregistrasi | 16 run di 2 eksperimen, `siaganusa-hujan` v1 `@champion`. [`docs/eksperimen-mlflow.md`](docs/eksperimen-mlflow.md) |
| Uji prompt injection nyata + pertahanan terdokumentasi | 11 serangan ke agen sungguhan, sebelum dan sesudah perbaikan. [`scripts/uji_injeksi.py`](scripts/uji_injeksi.py), [`tests/unit/test_injection_defense.py`](tests/unit/test_injection_defense.py) |

## ⚠️ Keterbatasan · *Known limitations*

Bagian terlemah sistem ini, ditulis terbuka supaya tidak disalahartikan:<br>
*The weakest parts of the system, stated openly:*

1. **Presisi Model A rendah (0,26).** Model dibuat untuk recall tinggi (0,75), jadi kira-kira 3 dari 4 hari yang diprediksi hujan ≥20 mm (peluang di atas ambang 0,13) ternyata tidak mencapainya. Data latih juga baru ±1,5 tahun, karena arsip prakiraan "sehari sebelumnya" baru ada sejak Februari 2024.<br>
   *Model A precision is low (0.26) by design for recall; only ±1.5 years of day-before forecast archives exist.*
2. **Model B (banjir per kecamatan) belum dibangun.** Label dari laporan warga PetaBencana terlalu bias: separuhnya latihan/uji, dan jumlah pelapor naik-turun antar-musim ([notebook 01](notebooks/01_petabencana_go_no_go.ipynb)). Sebagai gantinya dipakai indeks risiko berbobot manual, yang sudah diuji di MLflow.<br>
   *Model B was not built because the citizen-report label is too biased; a tested manual risk index is used instead.*
3. **Satu titik per kota.** Cuaca setiap kota diambil dari satu kelurahan, sehingga hujan lokal di kecamatan lain bisa terlewat.<br>
   *One data point per city; local rain elsewhere in the city can be missed.*
4. **Pertahanan injection berlapis, tapi lapis tengahnya tetap LLM.** Regex hanya menangkap pola umum; parafrase lolos ke Gemini, dan di titik itu yang menahan adalah system prompt, tool read-only, dan validator. Validator menandai angka atau istilah status yang mencurigakan, tetapi tidak menghapus jawaban.<br>
   *Regex catches common patterns only; paraphrases reach Gemini, where the system prompt, read-only tools, and the validator hold the line.*
5. **Bergantung pada layanan gratis.** Kuota Gemini gratis, dan batas per IP disimpan di memori tiap instance Vercel. Clean clone membangun RAG dari 8 dari 10 PDF, karena 2 PDF tidak punya URL unduhan publik.<br>
   *Free-tier dependencies; a clean clone indexes 8 of 10 guides (2 have no public download URL).*

## 🚧 Status & Roadmap

Proyek ini sedang dikembangkan (30 Oktober – 23 Desember 2026).<br>
*This project is under active development (30 October – 23 December 2026).*

- [x] Ide & perencanaan · *Idea & planning*
- [x] Snapshot prakiraan BMKG + Open-Meteo terjadwal · *Scheduled BMKG + Open-Meteo forecast snapshots*
- [x] Backfill historis, pembersihan, skema Postgres + PostGIS · *Historical backfill, cleaning, Postgres + PostGIS schema*
- [x] API FastAPI + dasbor web dengan data asli · *FastAPI + web dashboard on real data*
- [x] Debit sungai GloFAS + indeks risiko banjir (API) · *GloFAS river discharge + flood risk index (API)*
- [x] Model A dilatih & terdaftar di MLflow (`siaganusa-hujan@champion`), [notebook 04](notebooks/04_model_a_hujan.ipynb) · *Model A trained & registered in MLflow*
- [x] Prediksi Model A di dasbor: peluang + kelas Rendah/Sedang/Tinggi (job `predict`) · *Model A predictions on the dashboard*
- [x] Peringatan dini cuaca BMKG (nowcast CAP + PostGIS) di dasbor, peta, dan agen · *BMKG nowcast warnings in dashboard, map, and agent*
- [x] Model B machine learning dilatih & terdaftar di MLflow (`siaganusa-banjir@champion`), [notebook 05](notebooks/05_model_b_banjir.ipynb) · *Model B (ML) trained & registered in MLflow*
- [x] Prediksi Model B harian di database (job `predict_flood` → `flood_predictions`) dan `GET /api/flood-outlook` · *Daily Model B predictions stored and served by the API*
- [ ] Peringatan banjir di dasbor (#47) · *Flood warning in the dashboard*
- [x] Agen Gemini + 10 tool + RAG panduan resmi di Qdrant · *Gemini agent + 10 tools + RAG on official guides in Qdrant*
- [x] Halaman Tanya dengan "Lihat langkah agen" · *Ask page with agent steps*
- [ ] Laporan situasi otomatis · *Automatic situation report*
- [x] `docker compose up` dari clean clone tanpa langkah manual ([#34](https://github.com/AbdurraghibSS/Asisten-Cuaca/issues/34)) · *`docker compose up` from a clean clone, no manual steps*
- [x] Deploy gratis: Vercel + Neon + Qdrant Cloud + GitHub Actions · *Free deployment*
- [ ] Deploy Azure VM (opsional) · *Azure VM deployment (optional)*
- [x] Uji keamanan prompt injection ([`scripts/uji_injeksi.py`](scripts/uji_injeksi.py)) · *Prompt injection security testing*
- [ ] Halaman chat AI tersendiri ([#35](https://github.com/AbdurraghibSS/Asisten-Cuaca/issues/35)) · *Dedicated AI chat page*
- [ ] UAT agen AI ([#36](https://github.com/AbdurraghibSS/Asisten-Cuaca/issues/36)) · *AI agent UAT*
- [ ] PPT presentasi ([#37](https://github.com/AbdurraghibSS/Asisten-Cuaca/issues/37)) · *Presentation deck*
- [ ] Showcase — 23 Desember 2026

## 👥 Tim · *Team*

Dikerjakan oleh **Kelompok Blast Off**: Ariq ([@ariqnaufaal](https://github.com/ariqnaufaal)), Monika ([@simaya](https://github.com/simaya)), Erika ([@erikaastuti](https://github.com/erikaastuti)), Deki ([@ddenfi](https://github.com/ddenfi)), dan Abdur Raghib ([@AbdurraghibSS](https://github.com/AbdurraghibSS)). Cara kerja tim ada di [CONTRIBUTING.md](CONTRIBUTING.md).<br>
*Built by the **Blast Off** group. See CONTRIBUTING.md for how the team works.*

## 🎓 Konteks · *Context*

Final Project untuk bootcamp **AI Engineer — Digital Skola × Microsoft Azure**. Catatan belajar selengkapnya ada di repo [AI-Engineer-Training-with-DigitalSkola](https://github.com/AbdurraghibSS/AI-Engineer-Training-with-DigitalSkola).<br>
*Final Project for the **AI Engineer — Digital Skola × Microsoft Azure** bootcamp. Full learning notes are in the [AI-Engineer-Training-with-DigitalSkola](https://github.com/AbdurraghibSS/AI-Engineer-Training-with-DigitalSkola) repo.*

</div>

> [!WARNING]
> SIAGA NUSA **bukan** sistem peringatan dini resmi. Saat cuaca ekstrem atau banjir, selalu ikuti informasi dari BMKG dan BPBD setempat.<br>
> *SIAGA NUSA is **not** an official early-warning system. During extreme weather or floods, always follow BMKG and your local disaster management agency (BPBD).*
