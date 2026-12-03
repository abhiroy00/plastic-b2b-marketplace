# syntax=docker/dockerfile:1.7
# Backend image: Django + Gunicorn (also used for Celery worker/beat via command override).

FROM python:3.13-slim-bookworm AS builder
ENV PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /build
COPY requirements/base.txt requirements/base.txt
# Hash-pinned lock file: installation fails if any artefact differs from the lock.
RUN python -m venv /opt/venv \
    && /opt/venv/bin/pip install --require-hashes -r requirements/base.txt \
    && /opt/venv/bin/pip uninstall -y pip

FROM python:3.13-slim-bookworm AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH" \
    DJANGO_SETTINGS_MODULE=config.settings.production \
    STATIC_ROOT=/app/staticfiles \
    MEDIA_ROOT=/app/media \
    PRIVATE_MEDIA_ROOT=/app/private_media

# Apply Debian security updates published after the base image was built, and remove pip:
# nothing installs packages at runtime and its vendored libraries carry their own CVEs.
RUN apt-get update \
    && apt-get upgrade -y --no-install-recommends \
    && rm -rf /var/lib/apt/lists/* \
    && python -m pip uninstall -y pip

# Non-root user with a fixed UID so volume ownership is predictable on the host.
RUN groupadd --system --gid 10001 app \
    && useradd --system --uid 10001 --gid app --home-dir /app --shell /usr/sbin/nologin app \
    && mkdir -p /app/staticfiles /app/media /app/private_media \
    && chown -R app:app /app

COPY --from=builder /opt/venv /opt/venv
WORKDIR /app
COPY --chown=app:app . /app
RUN chmod +x /app/docker-entrypoint.sh

USER app
EXPOSE 8000
STOPSIGNAL SIGTERM
ENTRYPOINT ["/app/docker-entrypoint.sh"]
# --graceful-timeout lets in-flight requests finish on SIGTERM (docker stop).
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "3", \
     "--timeout", "30", "--graceful-timeout", "30", "--max-requests", "1000", \
     "--max-requests-jitter", "100", "--access-logfile", "-", "--worker-tmp-dir", "/dev/shm"]
