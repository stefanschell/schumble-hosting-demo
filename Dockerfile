FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Run as a non-root user. Schumble Sites mounts /data with Podman :U so it matches this UID.
RUN useradd --create-home --uid 1000 app \
    && mkdir -p /data \
    && chown app:app /data

COPY --chown=app:app app.py ./
COPY backup.py /usr/local/bin/schumble-backup
RUN chmod +x /usr/local/bin/schumble-backup

USER app

EXPOSE 8080

CMD ["python", "app.py"]
