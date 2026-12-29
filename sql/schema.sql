-- Skema SIAGA NUSA · idempotent, aman dijalankan berulang (CREATE ... IF NOT EXISTS).
--
-- Lapisan data:
--   raw_payloads            ELT: envelope JSON apa adanya (jsonb), diolah belakangan di SQL
--   forecast_bmkg           ETL: prakiraan resmi BMKG per 3 jam, sudah dibersihkan di pandas
--   forecast_hourly         ETL: prakiraan Open-Meteo per jam, satu baris per (run, jam)
--   obs_daily               ETL: hujan harian ERA5 (reanalysis) untuk akumulasi & label Model A
--   forecast_archive_daily  ETL: prakiraan yang terbit SEHARI SEBELUMNYA (Previous Runs), harian WIB, per model
--   rain_predictions        PREDIKSI SIAGA NUSA: peluang hujan ≥20 mm besok (Model A) per kota
--   flood_predictions       PREDIKSI SIAGA NUSA: peluang ada laporan banjir besok (Model B) per kota
--   river_points            titik pantau sungai: satu sel GloFAS per kota pilot
--   river_daily             ETL: debit harian GloFAS (riwayat + prakiraan) per titik
--   flood_reports           ETL: laporan banjir PetaBencana Jabodetabek + penanda latihan/uji
--   weather_alerts          RESMI BMKG: peringatan dini cuaca (nowcast CAP) + poligon wilayah
--   quarantine              baris yang ditolak validasi, disimpan untuk diperiksa
--   ingest_runs             log setiap job pipeline (untuk halaman Status)
--   agent_logs              log agen Tanya: pertanyaan, tool yang dipanggil, durasi, token
--   knowledge_df            frekuensi dokumen per kata korpus RAG (bobot IDF mode hemat)

CREATE EXTENSION IF NOT EXISTS postgis;

CREATE TABLE IF NOT EXISTS locations (
    slug  TEXT PRIMARY KEY,
    city  TEXT NOT NULL,
    name  TEXT NOT NULL,
    adm4  TEXT NOT NULL,
    lat   DOUBLE PRECISION NOT NULL,
    lon   DOUBLE PRECISION NOT NULL,
    tz    TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS raw_payloads (
    source      TEXT NOT NULL,
    location    TEXT NOT NULL,
    fetched_at  TIMESTAMPTZ NOT NULL,
    status      INTEGER,
    error       TEXT,
    payload     JSONB,
    loaded_at   TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (source, location, fetched_at)
);

CREATE TABLE IF NOT EXISTS forecast_bmkg (
    location          TEXT NOT NULL REFERENCES locations(slug),
    analysis_at       TIMESTAMPTZ NOT NULL,   -- waktu terbit prakiraan BMKG
    valid_at          TIMESTAMPTZ NOT NULL,   -- jam yang diprakirakan (awal blok 3 jam)
    first_fetched_at  TIMESTAMPTZ NOT NULL,   -- snapshot pertama yang memuat terbitan ini
    weather_code      INTEGER,
    weather_desc      TEXT,
    precip_mm         REAL,
    temperature_c     REAL,
    humidity_pct      REAL,
    cloud_cover_pct   REAL,
    wind_speed_kmh    REAL,
    wind_from         TEXT,
    PRIMARY KEY (location, analysis_at, valid_at)
);

CREATE TABLE IF NOT EXISTS forecast_hourly (
    location          TEXT NOT NULL REFERENCES locations(slug),
    issued_at         TIMESTAMPTZ NOT NULL,   -- = fetched_at snapshot (Open-Meteo tidak memberi waktu terbit)
    valid_at          TIMESTAMPTZ NOT NULL,
    precip_mm         REAL,
    rain_mm           REAL,
    precip_prob_pct   REAL,
    temperature_c     REAL,
    humidity_pct      REAL,
    pressure_hpa      REAL,
    wind_speed_kmh    REAL,
    wind_dir_deg      REAL,
    cloud_cover_pct   REAL,
    PRIMARY KEY (location, issued_at, valid_at)
);
CREATE INDEX IF NOT EXISTS idx_forecast_hourly_valid ON forecast_hourly (location, valid_at);

CREATE TABLE IF NOT EXISTS obs_daily (
    location   TEXT NOT NULL REFERENCES locations(slug),
    date       DATE NOT NULL,                 -- hari WIB/WITA lokal 00–24
    dataset    TEXT NOT NULL,                 -- era5 | era5_land
    precip_mm  REAL,
    PRIMARY KEY (location, date, dataset)
);
-- MAX(date) per dataset (endpoint status): PK diawali location, tidak bisa dipakai untuk ini.
CREATE INDEX IF NOT EXISTS idx_obs_daily_dataset_date ON obs_daily (dataset, date DESC);

CREATE TABLE IF NOT EXISTS forecast_archive_daily (
    location            TEXT NOT NULL REFERENCES locations(slug),
    date                DATE NOT NULL,          -- hari WIB 00–24 yang diprakirakan
    model               TEXT NOT NULL,          -- best_match | ecmwf_ifs025 | gfs_seamless | icon_seamless
    precip_d0_mm        REAL,                   -- run hari itu sendiri: HANYA untuk hari lampau (bukan fitur besok)
    precip_d1_mm        REAL,                   -- run ±24 jam sebelumnya
    precip_d1_max_mm_h  REAL,
    cape_d1_max         REAL,
    rh_d1_mean          REAL,
    cloud_d1_mean       REAL,
    pressure_d1_mean    REAL,
    wind_d1_max         REAL,
    PRIMARY KEY (location, date, model)
);

CREATE TABLE IF NOT EXISTS rain_predictions (
    location        TEXT NOT NULL REFERENCES locations(slug),
    target_date     DATE NOT NULL,            -- hari WIB yang diprediksi
    model_name      TEXT NOT NULL,            -- nama model terdaftar di MLflow
    model_version   TEXT NOT NULL,
    issued_at       TIMESTAMPTZ NOT NULL,     -- kapan prediksi terakhir dihitung
    prob            REAL NOT NULL,            -- peluang hujan harian ≥20 mm (terkalibrasi)
    level           TEXT NOT NULL,            -- Rendah | Sedang | Tinggi
    PRIMARY KEY (location, target_date, model_name, model_version)
);

CREATE TABLE IF NOT EXISTS flood_predictions (
    location        TEXT NOT NULL REFERENCES locations(slug),
    target_date     DATE NOT NULL,            -- hari WIB yang diprediksi
    model_name      TEXT NOT NULL,            -- nama model terdaftar di MLflow (siaganusa-banjir)
    model_version   TEXT NOT NULL,
    issued_at       TIMESTAMPTZ NOT NULL,     -- kapan prediksi terakhir dihitung
    prob            REAL NOT NULL,            -- peluang ada ≥1 laporan banjir PetaBencana dalam 20 km
    level           TEXT NOT NULL,            -- Rendah | Sedang | Tinggi
    warning         BOOLEAN NOT NULL,         -- TRUE = level Tinggi → peringatan di web
    drivers         JSONB NOT NULL DEFAULT '[]',  -- alasan peluang naik, kalimat awam (bisa kosong)
    PRIMARY KEY (location, target_date, model_name, model_version)
);

CREATE TABLE IF NOT EXISTS river_points (
    slug        TEXT PRIMARY KEY,
    location    TEXT NOT NULL REFERENCES locations(slug),
    river       TEXT NOT NULL,
    lat         DOUBLE PRECISION NOT NULL,    -- pusat sel GloFAS 0,05°
    lon         DOUBLE PRECISION NOT NULL,
    confidence  TEXT NOT NULL,                -- tinggi | sedang | rendah: sel ini benar-benar sungai yang dimaksud?
    note        TEXT
);

CREATE TABLE IF NOT EXISTS river_daily (
    point          TEXT NOT NULL REFERENCES river_points(slug),
    date           DATE NOT NULL,             -- hari UTC (GloFAS)
    discharge_m3s  REAL NOT NULL,
    is_forecast    BOOLEAN NOT NULL,          -- TRUE = prakiraan, masih bisa berubah
    PRIMARY KEY (point, date)
);

CREATE TABLE IF NOT EXISTS flood_reports (
    pkey              BIGINT PRIMARY KEY,
    created_at        TIMESTAMPTZ NOT NULL,
    lon               DOUBLE PRECISION NOT NULL,
    lat               DOUBLE PRECISION NOT NULL,
    region_code       TEXT,
    flood_depth_cm    INTEGER,
    text              TEXT,
    has_image         BOOLEAN NOT NULL,
    source            TEXT,
    cell              TEXT NOT NULL,          -- sel grid 0,05°
    exclusion_reason  TEXT,                   -- NULL = dipakai; selain itu latihan/uji/ledakan
    geom              GEOMETRY(Point, 4326) GENERATED ALWAYS AS (ST_SetSRID(ST_MakePoint(lon, lat), 4326)) STORED
);
CREATE INDEX IF NOT EXISTS idx_flood_reports_created ON flood_reports (created_at DESC);
CREATE INDEX IF NOT EXISTS idx_flood_reports_geom ON flood_reports USING GIST (geom);
-- Laporan yang dipakai (bukan latihan/uji): laporan terbaru & hitungan per periode di dasbor.
CREATE INDEX IF NOT EXISTS idx_flood_reports_used ON flood_reports (created_at DESC) WHERE exclusion_reason IS NULL;

CREATE TABLE IF NOT EXISTS quarantine (
    id          BIGSERIAL PRIMARY KEY,
    job         TEXT NOT NULL,
    reason      TEXT NOT NULL,
    record      JSONB NOT NULL,
    record_hash TEXT GENERATED ALWAYS AS (md5(record::text)) STORED,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (job, record_hash)                 -- baris yang sama tidak dikarantina dua kali
);

CREATE TABLE IF NOT EXISTS ingest_runs (
    id             BIGSERIAL PRIMARY KEY,
    job            TEXT NOT NULL,
    started_at     TIMESTAMPTZ NOT NULL,
    finished_at    TIMESTAMPTZ,
    status         TEXT NOT NULL,             -- running | ok | failed
    rows_read      INTEGER NOT NULL DEFAULT 0,
    rows_loaded    INTEGER NOT NULL DEFAULT 0,
    rows_rejected  INTEGER NOT NULL DEFAULT 0,
    detail         TEXT
);
CREATE INDEX IF NOT EXISTS idx_ingest_runs_job ON ingest_runs (job, started_at DESC);

-- Potongan RAG (panduan BNPB/BMKG/BPBD) tidak di sini, tetapi di vector DB Qdrant
-- (koleksi siaganusa-panduan, lihat pipeline/knowledge.py).
CREATE TABLE IF NOT EXISTS agent_logs (
    id             BIGSERIAL PRIMARY KEY,
    asked_at       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    question       TEXT NOT NULL,
    status         TEXT NOT NULL,             -- ok | blocked | error | unavailable
    model          TEXT,
    rounds         INTEGER NOT NULL DEFAULT 0,
    tools          JSONB NOT NULL DEFAULT '[]', -- [{name, args, ms, ok}]
    duration_ms    INTEGER,
    input_tokens   INTEGER,
    output_tokens  INTEGER,
    checks         JSONB,                     -- hasil validator jawaban
    detail         TEXT
);
CREATE INDEX IF NOT EXISTS idx_agent_logs_time ON agent_logs (asked_at DESC);

-- Peringatan dini cuaca BMKG (nowcast, CAP 1.2). Satu baris per dokumen CAP; isi tidak pernah
-- diubah (BMKG menerbitkan identifier baru untuk pembaruan). Aktif = expires_at > NOW().
CREATE TABLE IF NOT EXISTS weather_alerts (
    identifier       TEXT PRIMARY KEY,
    msg_type         TEXT,                    -- Alert | Update | Cancel
    sent_at          TIMESTAMPTZ NOT NULL,
    effective_at     TIMESTAMPTZ NOT NULL,
    expires_at       TIMESTAMPTZ NOT NULL,
    event            TEXT,                    -- mis. "Hujan Lebat dan Petir"
    urgency          TEXT,                    -- tingkat CAP apa adanya (BUKAN Waspada/Siaga/Awas)
    severity         TEXT,
    certainty        TEXT,
    headline         TEXT,
    description      TEXT,
    area_desc        TEXT,                    -- wilayah kerja kantor BMKG, bukan batas administratif
    province         TEXT,
    places           TEXT[],                  -- kecamatan yang disebut di description
    infographic_url  TEXT,
    cap_url          TEXT,
    fetched_at       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    geom             GEOMETRY(MultiPolygon, 4326)
);
CREATE INDEX IF NOT EXISTS idx_weather_alerts_expires ON weather_alerts (expires_at DESC);
CREATE INDEX IF NOT EXISTS idx_weather_alerts_geom ON weather_alerts USING GIST (geom);

-- Frekuensi dokumen tiap kata di korpus panduan (ditulis job knowledge). Baris '__n__' = jumlah potongan.
-- Disimpan di DB (bukan file) supaya API serverless (Vercel) bisa membacanya.
CREATE TABLE IF NOT EXISTS knowledge_df (
    word  TEXT PRIMARY KEY,
    df    INTEGER NOT NULL
);
