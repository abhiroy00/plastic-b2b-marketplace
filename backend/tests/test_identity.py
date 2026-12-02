import threading

import pytest
from django.db import IntegrityError, connection, transaction

from apps.accounts.models import Role, User
from apps.core.ids import format_public_id, next_public_id

from .factories import AdminFactory, CustomerFactory, SellerFactory

pytestmark = pytest.mark.django_db


def test_public_id_formats_per_role():
    assert CustomerFactory().public_id == "CU00001"
    assert CustomerFactory().public_id == "CU00002"
    assert SellerFactory().public_id == "SL0001"
    assert AdminFactory().public_id == "AD0001"


def test_format_public_id_supports_future_prefixes():
    assert format_public_id("ORD-2026-", 42, 5) == "ORD-2026-00042"
    assert format_public_id("RFQ-2026-", 7, 5) == "RFQ-2026-00007"


def test_sequences_are_independent_per_prefix():
    assert next_public_id("QT-2026-", 5) == "QT-2026-00001"
    assert next_public_id("QT-2027-", 5) == "QT-2027-00001"
    assert next_public_id("QT-2026-", 5) == "QT-2026-00002"


def test_email_is_normalised_and_case_insensitively_unique():
    user = CustomerFactory(email="Mixed.Case@Example.TEST")
    assert user.email == "mixed.case@example.test"
    with pytest.raises(IntegrityError), transaction.atomic():
        User.objects.bulk_create(
            [User(email="MIXED.CASE@example.test", role=Role.CUSTOMER, public_id="CU99999")]
        )


def test_only_super_admin_may_be_staff():
    seller = SellerFactory()
    seller.is_staff = True
    with pytest.raises(IntegrityError), transaction.atomic():
        seller.save()


def test_invalid_role_rejected_by_database():
    with pytest.raises(IntegrityError), transaction.atomic():
        User.objects.bulk_create([User(email="r@example.test", role="hacker", public_id="XX1")])


def test_create_user_rejects_unknown_role_and_missing_email():
    with pytest.raises(ValueError):
        User.objects.create_user("a@example.test", "x", role="nope")
    with pytest.raises(ValueError):
        User.objects.create_user("", "x")


def test_superuser_has_admin_role_and_flags():
    admin = AdminFactory()
    assert admin.role == Role.SUPER_ADMIN and admin.is_staff and admin.is_superuser
    assert admin.portals == ["admin"]


def test_passwords_are_hashed_not_stored():
    user = CustomerFactory(password="Another-Synthetic-1!")
    assert "Another-Synthetic-1!" not in user.password
    assert user.check_password("Another-Synthetic-1!")


def test_str_is_public_id_not_email():
    user = CustomerFactory()
    assert str(user) == user.public_id and user.email not in str(user)


@pytest.mark.django_db(transaction=True)
def test_public_id_generation_is_unique_under_concurrency():
    results: list[str] = []
    errors: list[Exception] = []

    def worker():
        try:
            results.append(next_public_id("CC", 4))
        except Exception as exc:  # pragma: no cover - failure path is asserted below
            errors.append(exc)
        finally:
            connection.close()

    threads = [threading.Thread(target=worker) for _ in range(12)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert not errors
    assert len(results) == len(set(results)) == 12
