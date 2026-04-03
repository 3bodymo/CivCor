###############################################################################
# Stage 1 — builder
###############################################################################
FROM python:3.10-slim AS builder

WORKDIR /build

# Install system build deps (needed to compile any C-ext wheels)
RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential \
        gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy only the dependency manifest first for better layer caching
COPY requirements.txt .

# Install into an isolated prefix so we can copy it cleanly to the final stage
RUN pip install --prefix=/install --no-cache-dir -r requirements.txt


###############################################################################
# Stage 2 — runtime
###############################################################################
FROM python:3.10-slim AS runtime

# Runtime system libraries required by OpenCV
# libgl1-mesa-glx was removed in Debian Trixie; libgl1 is the current replacement
RUN apt-get update && apt-get install -y --no-install-recommends \
        libgl1 \
        libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

# Non-root user
RUN groupadd --gid 1001 appgroup && \
    useradd  --uid 1001 --gid appgroup --no-create-home --shell /sbin/nologin appuser

WORKDIR /app

# Pull in pre-built Python packages from the builder stage
COPY --from=builder /install /usr/local

# Copy application source
COPY --chown=appuser:appgroup . .

# Ensure the outputs directory exists and is writable by appuser
# (will be overlaid by an EFS/volume mount in production)
RUN mkdir -p /app/outputs && chown appuser:appgroup /app/outputs

# Verify the required bundled assets are present
RUN test -f "data/Auswertung Fragebogen II; Blanco.xlsx" || \
    (echo "ERROR: bundled Excel template missing from image" && exit 1)
RUN test -f src/utils/questions.json || \
    (echo "ERROR: questions.json config missing from image" && exit 1)

USER appuser

EXPOSE 3001

CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "3001"]
