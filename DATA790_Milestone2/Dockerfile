FROM python:3.12-slim

ARG GIT_SHA=unknown
ENV GIT_SHA=$GIT_SHA PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    ANONYMIZED_TELEMETRY=False \
    AUDIT_LOG_PATH=/data/audit/events.jsonl

WORKDIR /srv
COPY requirements-app.txt .
RUN pip install --no-cache-dir -r requirements-app.txt

COPY milestone2_security ./milestone2_security
COPY app ./app
COPY data/football ./data/football
COPY index ./index
# Source file modes depend on the build host's filesystem; make them world-readable so the
# unprivileged runtime user can import the code.
RUN chmod -R a+rX /srv

# Run as an unprivileged user; /data is the only writable path.
RUN useradd --system --uid 10001 appuser \
    && mkdir -p /data/audit && chown -R appuser /data
USER 10001

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s --start-period=20s \
  CMD ["python", "-c", "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/health', timeout=2)"]

# UNC_AI_API_KEY and APP_API_KEYS are injected at runtime, never baked into the image.
# --proxy-headers: behind the Azure ingress, rate limiting must see the real client IP.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--forwarded-allow-ips", "*"]
