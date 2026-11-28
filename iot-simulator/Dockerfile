# GridGuard IoT Telemetry Simulator
# Build context: the iot-simulator folder.

FROM python:3.12-slim

# Python settings: no .pyc files, unbuffered logs (so `docker logs` shows output live).
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Create a normal user with no login shell. The app must never run as root.
RUN groupadd --system appuser \
    && useradd --system --gid appuser --home-dir /app --shell /usr/sbin/nologin appuser

WORKDIR /app

# Install dependencies first so Docker can cache this layer.
COPY requirements.txt .
RUN pip install -r requirements.txt

# Copy only the application code.
COPY --chown=appuser:appuser src ./src

# The CSV is NOT baked into the image. It is mounted as a read-only volume.
ENV SIMULATOR_CSV_PATH=/data/raw/Smart_Grid_Asset_Management_50000.csv

USER appuser

# Default command: replay the CSV forever.
# Engineers trigger faults with:
#   docker exec <container> python -m src.main inject --fault overheat --count 20
CMD ["python", "-m", "src.main", "run"]
