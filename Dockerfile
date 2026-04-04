
# ============================================================
# Stage 1 — Builder
# ============================================================
FROM python:3.10-slim AS builder

# Install build-time OS deps needed by OpenCV / Pillow wheels
RUN apt-get update && apt-get install -y --no-install-recommends \
        gcc \
        g++ \
        libgl1 \
        libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /build

# Copy dependency manifest first for layer-cache efficiency
COPY requirements.txt .

# Install into an isolated prefix so we can copy cleanly to final stage
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

# ============================================================
# Stage 2 — Final runtime image
# ============================================================
FROM python:3.10-slim AS runtime

# Runtime-only system libraries required by OpenCV
RUN apt-get update && apt-get install -y --no-install-recommends \
        libgl1 \
        libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

# Copy installed Python packages from builder
COPY --from=builder /install /usr/local

# Create a non-root user/group
RUN groupadd --gid 1001 appgroup \
 && useradd --uid 1001 --gid appgroup --no-create-home --shell /bin/false appuser

WORKDIR /app

# Copy application source
COPY --chown=appuser:appgroup . .

# Ensure the data/ directory exists (Excel templates must be present in repo)
# Ensure the outputs/ directory is writable by the app user at runtime
RUN mkdir -p /app/outputs /app/data \
 && chown -R appuser:appgroup /app/outputs /app/data

# Drop root privileges
USER appuser

# Expose FastAPI port
EXPOSE 3001

# Health-check so orchestrators can detect unhealthy containers
HEALTHCHECK --interval=30s --timeout=10s --start-period=15s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:3001/docs')" || exit 1

# Production start command
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "3001"]
