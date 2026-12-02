import pytest

from apps.audit.models import AuditLog, ImmutableError
from apps.audit.services import AuditAction, hash_identifier, record_audit

from .factories import TEST_PASSWORD

pytestmark = pytest.mark.django_db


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
