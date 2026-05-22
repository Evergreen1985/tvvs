# ── Stage 1: builder ─────────────────────────────────────────────────────────
FROM python:3.11-slim AS builder

WORKDIR /build

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc g++ libpq-dev libgl1 libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.docker.txt .

# Install CPU-only PyTorch first (much smaller than default CUDA build)
RUN pip install --no-cache-dir \
    torch==2.6.0+cpu torchvision==0.21.0+cpu \
    --index-url https://download.pytorch.org/whl/cpu

# Install EasyOCR + remaining requirements
RUN pip install --no-cache-dir easyocr==1.7.2
RUN pip install --no-cache-dir -r requirements.docker.txt

# ── Stage 2: runtime ──────────────────────────────────────────────────────────
FROM python:3.11-slim AS runtime

WORKDIR /app

# Runtime system libs (OpenCV, libpq)
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 libgl1 libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

# Copy installed packages from builder
COPY --from=builder /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin

# Copy application code
COPY . .

# Create upload directory
RUN mkdir -p /app/uploads /app/data

EXPOSE 8000

# Startup: initialise DB, seed if empty, then start production server
# UVICORN_WORKERS overrides the default; set in docker-compose for tuning.
ENV UVICORN_WORKERS=2
CMD ["sh", "-c", "\
  if [ -n \"$GOOGLE_CREDENTIALS_JSON\" ]; then \
    mkdir -p /app/google_creds && \
    echo \"$GOOGLE_CREDENTIALS_JSON\" > /app/google_creds/google_credentials.json && \
    echo '[startup] Google credentials written from env'; \
  fi && \
  python -c 'from app.database import init_db; init_db()' && \
  python -m app.seed_runner && \
  uvicorn app.main:app \
    --host 0.0.0.0 \
    --port 8000 \
    --workers ${UVICORN_WORKERS} \
    --proxy-headers \
    --forwarded-allow-ips='*' \
    --log-level info \
"]
