# Bundel Docker untuk Juri · Rencana Implementasi

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Juri cukup `git clone` + `docker compose up -d` lalu membuka `http://localhost:8010`, dengan image kustom yang sudah jadi di GHCR.

**Architecture:** Satu image kustom (`docker/Dockerfile`, FastAPI + dasbor + pipeline) dipakai dua service (`app`, `scheduler`), ditambah `imresamu/postgis` dan `qdrant/qdrant`. GitHub Actions membangun image ke GHCR dari `main` (multi-arch), `development` (amd64, untuk Coolify) dan tag `v*`. Scheduler mengisi DB kosong sendiri; perubahan kode hanya urutan saat mulai dan coba ulang job harian.

**Tech Stack:** Python 3.13 (image) / 3.11 (CI), FastAPI, APScheduler 3, Docker Compose v2, GitHub Actions (`docker/*-action`), GHCR.

**Spec:** `docs/superpowers/specs/2026-12-20-bundel-docker-juri-design.md`

## Global Constraints

- Semua teks (kode, komentar, commit, README) dalam Bahasa Indonesia; README tetap dwibahasa (Indonesia + *English italics*).
- Commit: `<type>: <apa yang berubah> (#34)`, tanpa baris atribusi.
- Image: `ghcr.io/blastoff-team/siaga-nusa`, compose `image: ghcr.io/blastoff-team/siaga-nusa:${SIAGA_TAG:-latest}`, **tanpa `build:`**.
- DB: `imresamu/postgis:16-3.5`, user/password/db `siaga`/`siaga`/`siaga_nusa`, port tidak dibuka ke host.
- Qdrant: `qdrant/qdrant:<versi stabil terbaru, di-pin>`, port tidak dibuka ke host.
- Hanya port `8010:8010` yang dibuka.
- Rahasia lewat `environment:` + `${VAR:-}` (`GEMINI_API_KEY`, `API_KEY`, `BASIC_AUTH_PASSWORD`), **bukan** `env_file:`.
- `KNOWLEDGE_DIR=/app/data/panduan`, volume `appdata:/app/data` dipakai bersama `app` dan `scheduler`.
- Coba ulang job harian: jeda `1, 2, 4, 8` menit, lalu berhenti dan menunggu jadwal 05.30.
- Workflow: `main` → `latest` + `sha-*` (amd64+arm64); `development` → `development` + `sha-*` (amd64); tag `v*` → nama tag + `sha-*` (amd64+arm64). Tanpa pemicu `pull_request`.
- MLflow, nginx, API bersama: tidak termasuk.
- `ruff check .` dan `pytest -q` tetap hijau (job CI `test`).

## Review Focus

1. **Clean clone tanpa `.env`**: `docker compose up -d` tidak boleh gagal atau memberi peringatan variabel kosong yang membingungkan; agen menjawab di mode hemat. → Task 3, Step 5.
2. **`.env` pengembangan ada di folder** (berisi `DATABASE_URL=...localhost:5434`): container tetap konek ke `db`, bukan localhost. → Task 3, Step 6.
3. **`docker compose down` lalu `up` lagi**: data tetap ada (volume), RAG tidak dibangun ulang, prediksi tidak dihitung ulang kalau sudah ada. → Task 3, Step 7.
4. **Mac Apple Silicon**: image `latest` punya manifest arm64, `imresamu/postgis` dan Qdrant jalan native. → Task 4, Step 4.
5. **Job harian gagal saat mulai (mis. Open-Meteo 429)**: dicoba lagi otomatis, job per jam dan peringatan tetap jalan selama menunggu. → Task 1, Step 1 (tes coba ulang) dan Task 3, Step 4 (log).

---

### Task 1: Scheduler · job harian sebelum RAG + coba ulang bertahap

**Files:**
- Modify: `pipeline/scheduler.py`
- Test: `tests/unit/test_scheduler.py`

**Interfaces:**
- Produces: `RETRY_DELAYS_MIN: tuple[int, ...] = (1, 2, 4, 8)`; `daily_with_retry(sched, attempt: int = 0) -> int` (menjalankan `daily()`; kalau hasilnya bukan 0 dan `attempt < len(RETRY_DELAYS_MIN)`, menambah job satu kali `id="daily-retry"`, `DateTrigger(run_date=now + RETRY_DELAYS_MIN[attempt] menit, timezone=TZ)`, `args=[sched, attempt + 1]`, `replace_existing=True`; mengembalikan kode `daily()`).
- Produces: `build_scheduler()` mendaftarkan job `daily` dengan `func=daily_with_retry`, `args=[sched]` (id tetap `daily`, jadwal 05.30 tetap).
- Produces: `main()` urutan saat mulai: `hourly()` → `alerts()` → `daily_with_retry(sched)` (hanya kalau `prediction_ready_for_tomorrow()` False) → `ensure_knowledge()` → `sched.start()`.

- [ ] **Step 1: Tulis tes yang gagal** di `tests/unit/test_scheduler.py`, memakai sched palsu yang mencatat `add_job(func, trigger, args, id, replace_existing)`:

```python
def test_daily_retry_backoff_1_2_4_8_lalu_berhenti(monkeypatch):
    monkeypatch.setattr(scheduler, "daily", lambda: 1)
    sched = FakeSched()
    for attempt, minutes in enumerate([1, 2, 4, 8]):
        before = datetime.now(scheduler.TZ)
        assert scheduler.daily_with_retry(sched, attempt) == 1
        job = sched.added[-1]
        assert job["id"] == "daily-retry" and job["args"] == [sched, attempt + 1] and job["replace_existing"]
        delta = job["trigger"].run_date - before
        assert timedelta(minutes=minutes) <= delta < timedelta(minutes=minutes, seconds=5)
    scheduler.daily_with_retry(sched, 4)
    assert len(sched.added) == 4  # percobaan ke-5 tidak ada

def test_daily_sukses_tidak_dijadwalkan_ulang(monkeypatch):
    monkeypatch.setattr(scheduler, "daily", lambda: 0)
    sched = FakeSched()
    assert scheduler.daily_with_retry(sched) == 0
    assert sched.added == []

def test_mulai_harian_sebelum_rag(monkeypatch):
    order = []
    # monkeypatch db.init_db, hourly, alerts, ensure_knowledge, daily_with_retry → order.append(nama)
    # prediction_ready_for_tomorrow → False; build_scheduler → FakeSched dengan start() kosong, get_jobs() → []
    scheduler.main()
    assert order == ["hourly", "alerts", "daily", "knowledge"]

def test_mulai_lewati_harian_kalau_prediksi_sudah_ada(monkeypatch):
    # sama seperti di atas, prediction_ready_for_tomorrow → True
    assert order == ["hourly", "alerts", "knowledge"]
```

Tes lama `test_jobs_and_next_fire_times` tetap dipakai apa adanya (id `daily` dan jadwalnya tidak berubah).

- [ ] **Step 2: Jalankan, pastikan gagal**

Run: `pytest tests/unit/test_scheduler.py -v`
Expected: FAIL (`daily_with_retry` tidak ada, urutan masih `knowledge` sebelum `daily`).

- [ ] **Step 3: Implementasi** `RETRY_DELAYS_MIN`, `daily_with_retry`, dan perubahan `build_scheduler()`/`main()` sesuai Interfaces. `build_scheduler()` membuat `sched` dulu lalu mendaftarkan `daily_with_retry` dengan `args=[sched]`; `main()` memanggil `build_scheduler()` sebelum menjalankan job saat mulai supaya coba ulang punya `sched`. Log `warning` setiap coba ulang dijadwalkan ("job harian gagal, dicoba lagi dalam N menit (percobaan k/4)") dan `error` saat menyerah. Perbarui docstring modul (urutan saat mulai + coba ulang). Job coba ulang yang `run_date`-nya lewat sebelum `sched.start()` tetap jalan karena `misfire_grace_time` 30 menit.

- [ ] **Step 4: Jalankan, pastikan lulus**

Run: `pytest tests/unit/test_scheduler.py tests/unit/test_knowledge_bootstrap.py -v && ruff check pipeline tests`
Expected: PASS, ruff bersih.

- [ ] **Step 5: Commit**

```bash
git add pipeline/scheduler.py tests/unit/test_scheduler.py
git commit -m "feat: job harian sebelum RAG dan coba ulang bertahap 1/2/4/8 menit (#34)"
```

---

### Task 2: Image kustom · `docker/Dockerfile`

**Files:**
- Create: `docker/Dockerfile` (dari `git mv docker/backend.Dockerfile docker/Dockerfile`)
- Delete: `docker/frontend.Dockerfile`, `docker/frontend-auth.sh`, `docker/nginx.conf.template`
- Modify: `api/main.py:104` dan `:715`, `api/security.py:38`, `pipeline/config.py:29` dan `:40` (komentar yang menyebut nginx/container frontend)

**Interfaces:**
- Produces: image yang, tanpa argumen tambahan, menjalankan `uvicorn api.main:app --host 0.0.0.0 --port 8010` dengan `SERVE_WEB=true`, berisi paket grup `[local,ml]`, folder `web/`, `sql/`, `models/`, user `siaga` (uid 1000) pemilik `/app/data`.

- [ ] **Step 1: Ubah Dockerfile**: `ARG EXTRAS="[local,ml]"`, tambah `COPY web ./web`, `ENV SERVE_WEB=true`, `EXPOSE 8010`, `CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8010"]`. Perbarui komentar kepala (satu image untuk `app` dan `scheduler`, dasbor disajikan FastAPI). Hapus tiga file nginx. Perbarui komentar di file Python yang disebut di atas supaya tidak lagi menyebut nginx/container frontend (tanpa mengubah perilaku).

- [ ] **Step 2: Build lokal**

Run: `docker build -f docker/Dockerfile -t ghcr.io/blastoff-team/siaga-nusa:latest .`
Expected: sukses. Catat ukuran (`docker images ghcr.io/blastoff-team/siaga-nusa`) untuk PR.

- [ ] **Step 3: Cek isi image**

Run: `docker run --rm ghcr.io/blastoff-team/siaga-nusa:latest python -c "import api.main, apscheduler, fastembed, mlflow, xgboost, pathlib; assert pathlib.Path('/app/web/index.html').exists(); print('ok')"`
Expected: `ok`.

- [ ] **Step 4: Tes unit tetap hijau**

Run: `ruff check . && pytest -q`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add -A docker api/main.py api/security.py pipeline/config.py
git commit -m "feat: satu image FastAPI + dasbor, buang container nginx (#34)"
```

---

### Task 3: `docker-compose.yml` + uji clean clone

**Files:**
- Create: `docker-compose.yml`

**Interfaces:**
- Consumes: image dari Task 2 (tag lokal `ghcr.io/blastoff-team/siaga-nusa:latest`), urutan mulai dari Task 1.
- Produces: service `db`, `qdrant`, `scheduler`, `app`; volume `pgdata`, `qdrant`, `appdata`; blok `x-app` bersama.

- [ ] **Step 1: Tulis `docker-compose.yml`** sesuai tabel di spec dan Global Constraints:
  - `db`: healthcheck `pg_isready -U siaga -d siaga_nusa` (interval 5s, retries 20).
  - `qdrant`: healthcheck `bash -c ':> /dev/tcp/127.0.0.1/6333'` (image Qdrant tanpa curl). Pin versi stabil terbaru (cek `docker manifest inspect qdrant/qdrant:<versi>` punya amd64 + arm64).
  - `x-app`: `image`, `restart: unless-stopped`, `environment` (`DATABASE_URL: postgresql+psycopg://siaga:siaga@db:5432/siaga_nusa`, `QDRANT_URL: http://qdrant:6333`, `KNOWLEDGE_DIR: /app/data/panduan`, tiga rahasia `${VAR:-}`), `volumes: [appdata:/app/data]`, `depends_on` db + qdrant `service_healthy`.
  - `scheduler`: `command: python -m pipeline.scheduler`.
  - `app`: `ports: ["8010:8010"]`, healthcheck `python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8010/health')"`.
  - Komentar kepala: cara pakai, kunci di `.env`, `SIAGA_TAG`.

- [ ] **Step 2: Validasi**

Run: `docker compose config --quiet`
Expected: tanpa output, exit 0.

- [ ] **Step 3: Commit dulu** (clone baru di langkah berikut hanya melihat yang sudah di-commit; perbaikan dari uji jadi commit tambahan):

```bash
git add docker-compose.yml
git commit -m "feat: docker-compose bundel juri (app, scheduler, postgis, qdrant) (#34)"
```

- [ ] **Step 3b: Jalankan dari clone baru** (folder terpisah, tanpa `.env`, image lokal dari Task 2):

```bash
git clone --branch feat/34-docker-api-bersama "D:/Codelab/Digital Skola/Asisten-Cuaca" <folder sementara>/clean && cd <folder sementara>/clean
docker compose up -d && docker compose ps
```
Expected: keempat service `running`, `db`/`qdrant`/`app` `healthy`.

- [ ] **Step 4: Pantau pengisian pertama**

Run: `docker compose logs -f scheduler` dan `docker stats --no-stream` berkala.
Expected: urutan log per jam → peringatan → harian → RAG; `predict_model_a` sukses memakai salinan `models/`. Catat: menit sampai prediksi ada, menit sampai RAG selesai, puncak RAM total. Kalau ada job harian gagal, log coba ulang terlihat dan job per jam tetap jalan.

- [ ] **Step 5: Cek sebagai juri tanpa kunci**

Run: `curl -fsS localhost:8010/health`, buka `http://localhost:8010` (dasbor + halaman Status terisi), dan `curl -fsS -X POST localhost:8010/api/chat -H 'Content-Type: application/json' -d '{"message":"Besok Jakarta hujan lebat?"}'`
Expected: `/health` OK; chat menjawab dari mode hemat (tanpa error 5xx).

- [ ] **Step 6: `.env` pengembangan tidak bocor**

Run: `printf 'DATABASE_URL=postgresql+psycopg://x:y@localhost:5434/z\n' > .env && docker compose up -d --force-recreate app && sleep 20 && curl -fsS localhost:8010/api/cities | head -c 200; rm .env`
Expected: data kembali normal (container tetap memakai `db`, bukan localhost).

- [ ] **Step 7: Restart mempertahankan data**

Run: `docker compose down && docker compose up -d && docker compose logs scheduler | tail -30`
Expected: tidak ada log "koleksi RAG kosong" dan tidak ada "prediksi besok belum ada"; dasbor langsung terisi.

- [ ] **Step 8: Bersihkan**

Run: `docker compose down -v` di folder clone, hapus folder clone. Perbaikan yang ditemukan di Step 3b–7 dibuat di repo kerja dan di-commit (`fix: ... (#34)`), lalu ulangi uji yang terdampak.

---

### Task 4: Workflow GHCR · `.github/workflows/image.yml`

**Files:**
- Create: `.github/workflows/image.yml`

**Interfaces:**
- Produces: tag image sesuai Global Constraints.

- [ ] **Step 1: Tulis workflow**:
  - `on`: `push.branches: [main, development]` dengan `paths` (`api/**`, `pipeline/**`, `web/**`, `sql/**`, `models/**`, `docker/**`, `pyproject.toml`, `.github/workflows/image.yml`); `push.tags: ['v*']`; `workflow_dispatch`.
  - `permissions: {contents: read, packages: write}`; `concurrency` per ref, `cancel-in-progress: true`.
  - Langkah: `actions/checkout@v4`, `docker/setup-qemu-action@v3`, `docker/setup-buildx-action@v3`, `docker/login-action@v3` (`ghcr.io`, `github.actor`, `secrets.GITHUB_TOKEN`), `docker/metadata-action@v5` (`images: ghcr.io/blastoff-team/siaga-nusa`; tags: `type=raw,value=latest,enable={{is_default_branch}}`, `type=ref,event=branch,enable=${{ github.ref == 'refs/heads/development' }}`, `type=ref,event=tag`, `type=sha`), `docker/build-push-action@v6` (`file: docker/Dockerfile`, `push: true`, `platforms: ${{ github.ref == 'refs/heads/development' && 'linux/amd64' || 'linux/amd64,linux/arm64' }}`, `cache-from/to: type=gha`).
  - Komentar kepala: kenapa `development` hanya amd64 (Coolify), package harus dibuat public sekali.

- [ ] **Step 2: Validasi sintaks**

Run: `python -c "import yaml,sys; yaml.safe_load(open('.github/workflows/image.yml'))" && (actionlint .github/workflows/image.yml || echo "actionlint tidak terpasang")`
Expected: tanpa error.

- [ ] **Step 3: Commit**

```bash
git add .github/workflows/image.yml
git commit -m "ci: bangun image ke GHCR dari main, development, dan tag rilis (#34)"
```

- [ ] **Step 4: Verifikasi setelah merge** (dicatat di PR sebagai checklist, dikerjakan setelah merge ke `development` lalu `main`):
  - workflow hijau di `development`; `docker manifest inspect ghcr.io/blastoff-team/siaga-nusa:development` → amd64.
  - Abdurraghib mengubah visibility package ke public; `docker logout ghcr.io && docker pull ghcr.io/blastoff-team/siaga-nusa:development` sukses tanpa login.
  - setelah merge ke `main`: `docker manifest inspect ghcr.io/blastoff-team/siaga-nusa:latest` → amd64 + arm64.

---

### Task 5: Dokumentasi

**Files:**
- Modify: `README.md`, `.env.example`, `docs/data-processing.md:384`

- [ ] **Step 1: README**:
  - "Dari clean clone": ganti NOTE + jalur Python dengan langkah juri (clone; opsional `.env` berisi `GEMINI_API_KEY=...` dari kunci yang dikirim tim lewat jalur privat; `docker compose up -d`; buka `http://localhost:8010`), waktu tunggu pengisian pertama (angka dari Task 3 Step 4), cek halaman Status, tanpa kunci = mode hemat, cadangan `docker build -f docker/Dockerfile -t ghcr.io/blastoff-team/siaga-nusa:latest .`, dan `SIAGA_TAG` (Coolify: `development`). Jalur Python dipindah ke "Pengembangan".
  - Tabel service: `db` (imresamu/postgis), `qdrant`, `scheduler`, `app` (http://localhost:8010); hapus `mlflow`, `backend`, `frontend`; kalimat MLflow dijalankan dari clone repo.
  - Diagram arsitektur: `WEB[nginx...]` → dasbor disajikan FastAPI.
  - Tabel rubrik baris "`docker compose up` dari clean clone": bukti `docker-compose.yml` + image GHCR.
  - Keterbatasan #5: hapus `network_mode: host`.
  - Roadmap: centang item #34.
  - Kebutuhan minimum: sesuaikan RAM/disk kalau pengukuran Task 3 melebihi 4 GB / 10 GB.
- [ ] **Step 2: `.env.example`**: catatan di atas bahwa `docker compose` hanya membaca `GEMINI_API_KEY`, `API_KEY`, `BASIC_AUTH_PASSWORD` (dan `SIAGA_TAG`); variabel lain untuk menjalankan tanpa Docker.
- [ ] **Step 3: `docs/data-processing.md:384`**: perintah compose disesuaikan (app 8010, tanpa nginx/backend 8011).
- [ ] **Step 4: Cek tautan dan sisa rujukan**

Run: `grep -rn "nginx\|backend.Dockerfile\|8011\|network_mode" README.md docs/*.md .env.example`
Expected: tidak ada rujukan yang salah (sisa hanya konteks sejarah bila ada).

- [ ] **Step 5: Commit**

```bash
git add README.md .env.example docs/data-processing.md
git commit -m "docs: cara menjalankan bundel Docker untuk juri (#34)"
```

---

### Task 6: PR ke `development`

- [ ] **Step 1:** `ruff check . && pytest -q` → PASS.
- [ ] **Step 2:** `git push -u origin feat/34-docker-api-bersama`, buka PR ke `development` berisi: ringkasan, `Closes #34` (dengan catatan lingkup: API bersama dan MLflow di-drop, lihat spec), hasil uji Task 3 (waktu pengisian, puncak RAM, ukuran image, OS yang dipakai), checklist Task 4 Step 4 untuk setelah merge, dan catatan perubahan kontrak bersama: tidak ada (`sql/schema.sql`, `api/schemas.py` tidak disentuh).
