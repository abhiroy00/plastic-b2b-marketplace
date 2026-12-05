"""Synthetic test data only. Phase 1: login/logout auditing and append-only
immutability. Phase 13 FR-ADM-02: read-only admin view of the same AuditLog,
filterable by action and target type."""

import pytest

from apps.audit.models import AuditLog, ImmutableError
from apps.audit.services import AuditAction, hash_identifier, record_audit

from .factories import TEST_PASSWORD

pytestmark = pytest.mark.django_db

ADMIN_URL = "/api/v1/audit/admin/"


def test_successful_login_is_audited(client, customer, do_login):
    do_login(client, customer)
    entry = AuditLog.objects.get(action=AuditAction.LOGIN_SUCCESS)
    assert entry.actor == customer and entry.actor_public_id == customer.public_id
    assert entry.request_id


def test_failed_login_audit_never_stores_raw_email_or_password(client, csrf):
    client.post(
        "/api/v1/auth/login/",
        {"email": "victim@example.test", "password": TEST_PASSWORD},
        format="json",
        **csrf(client),
    )
    entry = AuditLog.objects.get(action=AuditAction.LOGIN_FAILED)
    dump = str(entry.metadata) + entry.actor_public_id
    assert "victim" not in dump and TEST_PASSWORD not in dump
    assert entry.metadata["identifier"] == hash_identifier("victim@example.test")


def test_logout_is_audited(client, customer, do_login, csrf):
    do_login(client, customer)
    client.post("/api/v1/auth/logout/", **csrf(client))
    assert AuditLog.objects.filter(action=AuditAction.LOGOUT).count() == 1


def test_audit_entries_are_append_only():
    entry = record_audit("test.action", target_type="x", target_id="1")
    entry.action = "tampered"
    with pytest.raises(ImmutableError):
        entry.save()
    with pytest.raises(ImmutableError):
        entry.delete()
    with pytest.raises(ImmutableError):
        AuditLog.objects.all().update(action="tampered")
    with pytest.raises(ImmutableError):
        AuditLog.objects.all().delete()
    assert AuditLog.objects.get(pk=entry.pk).action == "test.action"


# --- Phase 13: admin-facing read endpoint ------------------------------------


def test_anonymous_cannot_access_audit_log(client):
    assert client.get(ADMIN_URL).status_code == 401


def test_non_admin_cannot_access_audit_log(client, do_login, customer_with_org):
    user, _org = customer_with_org
    do_login(client, user)
    assert client.get(ADMIN_URL).status_code == 403


def test_admin_lists_and_filters_audit_log(client, do_login, admin_user, customer_with_org):
    user, _org = customer_with_org
    record_audit(AuditAction.LOGIN_SUCCESS, actor=user, target_type="user", target_id=str(user.id))
    record_audit(AuditAction.LOGOUT, actor=user, target_type="user", target_id=str(user.id))

    do_login(client, admin_user)
    r = client.get(ADMIN_URL)
    assert r.status_code == 200
    assert r.json()["count"] >= 2

    r = client.get(ADMIN_URL, {"action": AuditAction.LOGIN_SUCCESS})
    assert r.status_code == 200
    assert all(row["action"] == AuditAction.LOGIN_SUCCESS for row in r.json()["results"])


def test_admin_audit_log_entry_exposes_no_raw_user_fields(
    client, do_login, admin_user, customer_with_org
):
    """D-05: only ``actor_public_id`` (survives deletion), never a raw user id/email."""
    user, _org = customer_with_org
    record_audit(AuditAction.LOGIN_SUCCESS, actor=user, target_type="user", target_id=str(user.id))

    do_login(client, admin_user)
    r = client.get(ADMIN_URL)
    row = r.json()["results"][0]
    assert "actor_public_id" in row
    assert "actor" not in row
    assert "email" not in row
