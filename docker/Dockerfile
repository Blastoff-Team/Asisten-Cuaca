# SIAGA NUSA · satu image untuk API + dasbor (service `app`) dan penjadwal pipeline (service `scheduler`).
# Image jadi ada di GHCR (dibangun .github/workflows/image.yml); build lokal hanya sebagai cadangan:
#   docker build -f docker/Dockerfile -t ghcr.io/abdurraghibss/siaga-nusa:latest .
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Kode dipasang editable supaya REPO_ROOT tetap /app (dipakai untuk sql/, web/, models/).
# EXTRAS: local = embedding RAG lokal (fastembed) + APScheduler, ml = memuat Model A (scikit-learn, MLflow, XGBoost).
ARG EXTRAS="[local,ml]"
# 1) Dependensi saja, dibaca dari pyproject.toml. Layer ini hanya dibangun ulang kalau pyproject berubah,
#    jadi mengubah kode tidak memasang ulang paket ML (±10 menit → beberapa detik).
COPY pyproject.toml ./
RUN python -c "import tomllib; p = tomllib.load(open('pyproject.toml', 'rb'))['project']; \
extras = [e for e in '${EXTRAS}'.strip('[]').split(',') if e]; \
print('\n'.join(p['dependencies'] + [d for e in extras for d in p['optional-dependencies'][e]]))" > /tmp/requirements.txt \
 && pip install -r /tmp/requirements.txt
# 2) Kode, dipasang tanpa dependensi.
COPY pipeline ./pipeline
COPY api ./api
COPY sql ./sql
COPY web ./web
# Salinan Model A @champion: dipakai job predict karena MLflow tidak ikut bundel.
COPY models ./models
RUN pip install --no-deps -e .

# Jalankan sebagai pengguna biasa, bukan root. /app/data jadi volume (PDF panduan, cache model embedding).
RUN useradd --create-home --uid 1000 siaga && mkdir -p /app/data && chown -R siaga /app/data
USER siaga

ENV SERVE_WEB=true
EXPOSE 8010
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8010"]
