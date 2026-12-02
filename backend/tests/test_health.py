from unittest import mock

import pytest

pytestmark = pytest.mark.django_db


def test_health_is_up_without_auth(client):
    r = client.get("/api/v1/health/")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_ready_checks_database_and_cache(client):
    r = client.get("/api/v1/ready/")
    assert r.status_code == 200
    assert r.json() == {"status": "ready", "checks": {"database": "ok", "cache": "ok"}}


def test_ready_reports_failure_without_leaking_details(client):
    with mock.patch(
        "apps.core.views.connection.cursor",
        side_effect=RuntimeError("host=db.internal password=hunter2"),
    ):
        r = client.get("/api/v1/ready/")
    assert r.status_code == 503
    body = r.content.decode()
    assert r.json()["checks"]["database"] == "fail"
    for leaked in ("hunter2", "db.internal", "RuntimeError", "host="):
        assert leaked not in body


def test_ready_reports_cache_failure(client):
    with mock.patch("apps.core.views.cache.get", return_value=None):
        r = client.get("/api/v1/ready/")
    assert r.status_code == 503
    assert r.json()["checks"]["cache"] == "fail"


def test_health_responses_carry_request_id_and_security_headers(client):
    r = client.get("/api/v1/health/")
    assert r["X-Request-ID"]
    assert "frame-ancestors 'none'" in r["Content-Security-Policy"]
    assert r["Cache-Control"] == "no-store"
    assert r["X-Content-Type-Options"] == "nosniff"
