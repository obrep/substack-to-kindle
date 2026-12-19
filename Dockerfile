FROM python:3.14-slim
RUN apt-get update && apt-get install -y --no-install-recommends calibre fonts-liberation && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY pyproject.toml .
RUN pip install --no-cache-dir .
COPY processor.py .
# Default non-root user for plain `docker run`; docker-compose overrides it with PUID/PGID.
RUN useradd -m -u 1000 appuser && mkdir -p /app/output && chown appuser:appuser /app/output
USER appuser
CMD ["python", "-u", "processor.py", "--daemon", "--kindle", "--output-dir", "/app/output"]
