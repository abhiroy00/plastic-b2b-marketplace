"""Synthetic test data only. Phase 13 FR-ADM-03: generic admin-configurable
platform settings UI backing endpoint (GST/commission keep their own typed
endpoint in apps.payments, D-02/D-04)."""

import pytest

from apps.audit.services import AuditAction
from apps.core.models import PlatformSetting

pytestmark = pytest.mark.django_db

LIST_URL = "/api/v1/admin/settings/"


def _upsert_url(key: str) -> str:
    return f"/api/v1/admin/settings/{key}/"


def test_anonymous_cannot_access_settings(client):
    assert client.get(LIST_URL).status_code == 401


def test_non_admin_cannot_access_settings(client, do_login, customer_with_org):
    user, _org = customer_with_org
    do_login(client, user)
    assert client.get(LIST_URL).status_code == 403


def test_admin_creates_lists_and_updates_a_setting(client, do_login, csrf, admin_user):
    do_login(client, admin_user)

    r = client.put(
        _upsert_url("support_email"),
        {"value": "support@example.test", "description": "Support inbox", "is_public": True},
        format="json",
        **csrf(client),
    )
    assert r.status_code == 200, r.json()
    assert r.json()["key"] == "support_email"

    r = client.get(LIST_URL)
    assert r.status_code == 200
    assert any(row["key"] == "support_email" for row in r.json())

    r = client.put(
        _upsert_url("support_email"),
        {"value": "help@example.test"},
        format="json",
        **csrf(client),
    )
    assert r.status_code == 200
    assert r.json()["value"] == "help@example.test"
    assert PlatformSetting.objects.filter(key="support_email").count() == 1


def test_updating_a_setting_is_audited(client, do_login, csrf, admin_user):
    from apps.audit.models import AuditLog

    do_login(client, admin_user)
    client.put(
        _upsert_url("banner_message"),
        {"value": "Scheduled maintenance tonight"},
        format="json",
        **csrf(client),
    )
    assert AuditLog.objects.filter(
        action=AuditAction.PLATFORM_SETTINGS_UPDATED, target_id="banner_message"
    ).exists()
