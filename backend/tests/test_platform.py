import json
import logging
import subprocess
import sys
from pathlib import Path
from unittest import mock

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.core.management.base import CommandError

from apps.accounts.models import User
from apps.core.logging import JSONFormatter, RedactionFilter, redact
from apps.core.services import get_platform_setting, set_platform_setting
from apps.core.tasks import flush_expired_tokens, ping
from apps.core.uploads import validate_upload

BACKEND_DIR = Path(__file__).resolve().parent.parent


# --- request IDs / error envelope ----------------------------------------------
def test_request_id_is_echoed_when_valid_and_replaced_when_not(client):
    ok = client.get("/api/v1/health/", HTTP_X_REQUEST_ID="trace-1234567890")
    assert ok["X-Request-ID"] == "trace-1234567890"
    bad = client.get("/api/v1/health/", HTTP_X_REQUEST_ID="x\r\nInjected: 1")
    assert bad["X-Request-ID"] != "x\r\nInjected: 1" and len(bad["X-Request-ID"]) == 32


def test_unknown_route_is_json_404_for_api(client):
    r = client.get("/api/v1/does-not-exist/")
    assert r.status_code == 404


@pytest.mark.django_db
def test_unhandled_exception_returns_generic_500_with_request_id(client, customer, do_login):
    do_login(client, customer)
    client.raise_request_exception = False
    with mock.patch(
        "apps.accounts.views.UserSerializer",
        side_effect=RuntimeError("SECRET-INTERNALS postgres://u:p@h"),
    ):
        r = client.get("/api/v1/auth/me/")
    assert r.status_code == 500
    body = r.content.decode()
    assert "SECRET-INTERNALS" not in body and "postgres://" not in body
    assert r.json()["error"]["code"] == "server_error"
    assert r.json()["error"]["request_id"] == r["X-Request-ID"]


@pytest.mark.django_db
def test_method_not_allowed_uses_envelope(client):
    r = client.post("/api/v1/health/", **{"HTTP_X_CSRFTOKEN": "x"})
    assert r.status_code == 405
    assert r.json()["error"]["code"] == "method_not_allowed"


# --- logging --------------------------------------------------------------------
@pytest.mark.parametrize(
    "raw",
    [
        "password=hunter2 ok",
        'token: "abc.def"',
        "Authorization: Bearer abcdef123456",
        "contact jane.doe@example.com now",
        "pcm_refresh=eyJhbGciOiJIUzI1NiJ9.eyJ1c2VyIjoxfQ.c2lnbmF0dXJl",
        '{"account_number": "123456789012"}',
    ],
)
def test_redaction_removes_secrets_and_pii(raw):
    out = redact(raw)
    for leaked in (
        "hunter2",
        "abc.def",
        "abcdef123456",
        "jane.doe",
        "c2lnbmF0dXJl",
        "123456789012",
    ):
        assert leaked not in out
    assert "[REDACTED]" in out


def test_json_log_line_is_structured_and_redacted():
    record = logging.LogRecord(
        "t", logging.INFO, __file__, 1, "login password=%s", ("s3cret",), None
    )
    assert RedactionFilter().filter(record)
    payload = json.loads(JSONFormatter().format(record))
    assert payload["level"] == "INFO" and "s3cret" not in payload["message"]
    assert "request_id" in payload and "ts" in payload


# --- platform settings / cache ----------------------------------------------------
@pytest.mark.django_db
def test_platform_setting_roundtrip_and_cache_invalidation():
    assert get_platform_setting("commission.default", {"pct": "0"}) == {"pct": "0"}
    set_platform_setting("commission.default", {"pct": "2.50"}, description="x")
    assert get_platform_setting("commission.default") == {"pct": "2.50"}
    set_platform_setting("commission.default", {"pct": "3.00"})
    assert get_platform_setting("commission.default") == {"pct": "3.00"}


# --- uploads ----------------------------------------------------------------------
def _upload(name, content):
    return SimpleUploadedFile(name, content)


def test_valid_pdf_and_png_pass():
    assert validate_upload(_upload("doc.pdf", b"%PDF-1.7 body")) == "application/pdf"
    assert validate_upload(_upload("a.PNG", b"\x89PNG\r\n\x1a\n" + b"0" * 10)) == "image/png"
    assert validate_upload(_upload("a.jpeg", b"\xff\xd8\xff\xe0" + b"0" * 10)) == "image/jpeg"


@pytest.mark.parametrize(
    ("name", "content", "code"),
    [
        ("evil.pdf", b"MZ\x90\x00 executable", "file_type_not_allowed"),
        ("page.html", b"<html><script>", "file_type_not_allowed"),
        ("real.pdf.exe", b"%PDF-1.4 x", "file_ext_mismatch"),
        ("image.pdf", b"\x89PNG\r\n\x1a\n" + b"0" * 10, "file_ext_mismatch"),
        ("empty.pdf", b"", "file_empty"),
    ],
)
def test_bad_uploads_are_rejected(name, content, code):
    from django.core.exceptions import ValidationError

    with pytest.raises(ValidationError) as exc:
        validate_upload(_upload(name, content))
    assert exc.value.code == code


def test_oversized_upload_rejected(settings):
    from django.core.exceptions import ValidationError

    settings.UPLOAD_MAX_BYTES = 10
    with pytest.raises(ValidationError) as exc:
        validate_upload(_upload("big.pdf", b"%PDF-" + b"0" * 50))
    assert exc.value.code == "file_too_large"


# --- celery -----------------------------------------------------------------------
def test_celery_ping_task_smoke():
    assert ping.delay().get() == "pong"


@pytest.mark.django_db
def test_flush_expired_tokens_task_runs():
    flush_expired_tokens.delay().get()


def test_celery_beat_schedule_and_reliability_settings(settings):
    assert "flush-expired-refresh-tokens" in settings.CELERY_BEAT_SCHEDULE
    assert settings.CELERY_TASK_ACKS_LATE is True
    assert settings.CELERY_WORKER_PREFETCH_MULTIPLIER == 1
    assert settings.CELERY_TASK_TIME_LIMIT > settings.CELERY_TASK_SOFT_TIME_LIMIT


# --- metrics ----------------------------------------------------------------------
@pytest.mark.django_db
def test_metrics_reachable_internally_but_hidden_behind_proxy(client):
    assert client.get("/metrics").status_code == 200
    assert client.get("/metrics", HTTP_X_FORWARDED_FOR="203.0.113.9").status_code == 404


# --- dev seed command -------------------------------------------------------------
@pytest.mark.django_db
def test_seed_command_refuses_outside_development():
    with pytest.raises(CommandError):
        call_command("seed_dev_users")


@pytest.mark.django_db
def test_seed_command_creates_synthetic_accounts_in_development(settings):
    settings.DEBUG = True
    settings.ENVIRONMENT = "development"
    call_command("seed_dev_users", password="Dev-Only-Pass-1234!", stdout=mock.MagicMock())
    call_command("seed_dev_users", password="Dev-Only-Pass-1234!", stdout=mock.MagicMock())
    assert User.objects.filter(email__endswith="@example.test").count() == 3
    assert User.objects.get(email="admin@example.test").is_staff


# --- production configuration validation --------------------------------------------
def _run_settings(
    env_extra: dict, code: str = "import django; django.setup()"
) -> subprocess.CompletedProcess:
    import os

    env = {k: v for k, v in os.environ.items() if k.startswith(("SYSTEMROOT", "PATH", "TEMP"))}
    env.update({"DJANGO_SETTINGS_MODULE": "config.settings.production", **env_extra})
    return subprocess.run(  # noqa: S603
        [sys.executable, "-c", code],
        cwd=BACKEND_DIR,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )


GOOD_PROD_ENV = {
    "DJANGO_SECRET_KEY": "k" * 64 + "-unit-test-production-validation",
    "DJANGO_ALLOWED_HOSTS": "app.example.test",
    "CSRF_TRUSTED_ORIGINS": "https://app.example.test",
    "CORS_ALLOWED_ORIGINS": "https://app.example.test",
}


def test_production_settings_accept_valid_configuration():
    r = _run_settings(GOOD_PROD_ENV)
    assert r.returncode == 0, r.stderr


@pytest.mark.parametrize(
    "override",
    [
        {"DJANGO_SECRET_KEY": "insecure-dev-only-key-do-not-use-in-production" * 2},
        {"DJANGO_SECRET_KEY": "short"},
        {"DJANGO_ALLOWED_HOSTS": "*"},
        {"DJANGO_ALLOWED_HOSTS": ""},
        {"CSRF_TRUSTED_ORIGINS": "http://app.example.test"},
        {"CSRF_TRUSTED_ORIGINS": ""},
        {"CORS_ALLOWED_ORIGINS": "http://insecure.example.test"},
    ],
)
def test_production_settings_refuse_unsafe_configuration(override):
    r = _run_settings({**GOOD_PROD_ENV, **override})
    assert r.returncode != 0
    assert "ImproperlyConfigured" in r.stderr


def test_django_deploy_check_passes_with_production_settings():
    r = _run_settings(
        GOOD_PROD_ENV,
        "import django; django.setup(); from django.core.management import call_command; "
        "call_command('check', '--deploy', '--fail-level', 'WARNING')",
    )
    assert r.returncode == 0, r.stdout + r.stderr
