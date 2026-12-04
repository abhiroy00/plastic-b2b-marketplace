# syntax=docker/dockerfile:1.7
# Backend image: Django + Gunicorn (also used for Celery worker/beat via command override).

FROM python:3.13-slim-bookworm AS builder
ENV PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /build
COPY requirements/base.txt requirements/base.txt
# Hash-pinned lock file: installation fails if any artefact differs from the lock.
RUN python -m venv /opt/venv \
    # Upgrade pip/setuptools first: the base image's bundled pip vendors its own copies
    # of setuptools/urllib3/msgpack, which lag behind and trip the Trivy CI scan on their
    # own known CVEs - neither package is in the hash-pinned lock below, so this cannot
    # conflict with --require-hashes.
    && /opt/venv/bin/pip install --upgrade pip setuptools \
    && /opt/venv/bin/pip install --require-hashes -r requirements/base.txt
# TEMP DIAGNOSTIC (Phase 15 polish, remove once the Trivy finding is pinpointed).
RUN echo "=== setuptools metadata locations (builder, incl. venv) ===" \
    && find / -xdev -iname "setuptools*" \( -iname "*.dist-info" -o -iname "*.egg-info" -o -iname "*.egg-link" \) 2>/dev/null; true

FROM python:3.13-slim-bookworm AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH" \
    DJANGO_SETTINGS_MODULE=config.settings.production \
    STATIC_ROOT=/app/staticfiles \
    MEDIA_ROOT=/app/media \
    PRIVATE_MEDIA_ROOT=/app/private_media

# Pull in Debian security patches released after this base image was built (e.g.
# libpam-modules/libzstd1/zlib1g CVEs the Trivy CI scan catches) - the base image tag
# itself is not repinned often enough to carry these automatically.
RUN apt-get update \
    && apt-get upgrade -y \
    && rm -rf /var/lib/apt/lists/*

# This stage's own base image ships a system-wide pip (outside /opt/venv, which is only
# COPY'd in below) bundling old setuptools/urllib3/msgpack - Trivy scans the whole image
# filesystem, so it flags these even though the app never uses them. Upgrading the
# *system* pip here (absolute path, since PATH is already pointed at the not-yet-copied
# venv) removes the CVE at the source instead of ignoring the finding.
RUN /usr/local/bin/python3 -m pip install --upgrade pip setuptools
# TEMP DIAGNOSTIC (Phase 15 polish, remove once the Trivy finding is pinpointed): list
# every setuptools metadata location in this stage's filesystem, dist-info AND the
# older egg-info/egg-link format (which the first diagnostic pass may have missed).
RUN echo "=== setuptools metadata locations (runtime, system) ===" \
    && find / -xdev -iname "setuptools*" \( -iname "*.dist-info" -o -iname "*.egg-info" -o -iname "*.egg-link" \) 2>/dev/null; true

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
