import pytest
from django.core import mail

from apps.accounts.models import EmailOTP, OTPPurpose, Role, User
from apps.organizations.models import MembershipRole, Organization

from .factories import TEST_PASSWORD, CustomerFactory

pytestmark = pytest.mark.django_db

REGISTER = "/api/v1/auth/register/"
VERIFY_REQUEST = "/api/v1/auth/email/verify/request/"
VERIFY_CONFIRM = "/api/v1/auth/email/verify/confirm/"
RESET_REQUEST = "/api/v1/auth/password/reset/request/"
RESET_CONFIRM = "/api/v1/auth/password/reset/confirm/"
CHANGE_PASSWORD = "/api/v1/auth/password/change/"
ME = "/api/v1/auth/me/"

VALID_PASSWORD = "Correct-Horse-Battery-9!"


def _register(client, csrf, **overrides):
    payload = {
        "email": "newcustomer@example.test",
        "password": VALID_PASSWORD,
        "full_name": "New Customer",
        "role": "customer",
        "organization_name": "New Customer Co",
        **overrides,
    }
    return client.post(REGISTER, payload, format="json", **csrf(client))


def test_register_creates_user_org_and_signs_in(client, csrf):
    r = _register(client, csrf)
    assert r.status_code == 201
    body = r.json()
    assert body["role"] == "customer" and body["email_verified"] is False
    user = User.objects.get(email="newcustomer@example.test")
    assert user.public_id.startswith("CU")
    org = Organization.objects.get(name="New Customer Co")
    assert org.memberships.get(user=user).role == MembershipRole.OWNER
    # Signed in immediately: cookies present and /me/ works without a fresh login.
    assert client.get(ME).status_code == 200


def test_register_rejects_duplicate_email(client, csrf, customer):
    r = _register(client, csrf, email=customer.email)
    assert r.status_code == 400
    assert "email" in r.json()["error"]["details"]


def test_register_rejects_weak_password(client, csrf):
    r = _register(client, csrf, password="short")
    assert r.status_code == 400
    assert "password" in r.json()["error"]["details"]


def test_register_rejects_admin_role(client, csrf):
    r = _register(client, csrf, role="super_admin")
    assert r.status_code == 400


def test_register_sends_verification_email(client, csrf):
    _register(client, csrf)
    assert len(mail.outbox) == 1
    assert "verification code" in mail.outbox[0].body


def test_register_requires_csrf(client):
    r = client.post(REGISTER, {"email": "x@example.test"}, format="json")
    assert r.status_code == 403


def test_seller_registration_creates_seller_organization(client, csrf):
    r = _register(
        client,
        csrf,
        email="newseller@example.test",
        role="seller",
        organization_name="New Seller Co",
    )
    assert r.status_code == 201
    user = User.objects.get(email="newseller@example.test")
    assert user.role == Role.SELLER and user.public_id.startswith("SL")


def test_email_verification_flow(client, csrf):
    _register(client, csrf)
    user = User.objects.get(email="newcustomer@example.test")
    assert EmailOTP.objects.filter(user=user, purpose=OTPPurpose.EMAIL_VERIFY).exists()
    sent = mail.outbox[-1].body
    digits = "".join(ch for ch in sent.split("code is ")[1].split(".")[0] if ch.isdigit())
    r = client.post(VERIFY_CONFIRM, {"code": digits}, format="json", **csrf(client))
    assert r.status_code == 200
    assert r.json()["email_verified"] is True
    user.refresh_from_db()
    assert user.email_verified_at is not None


def test_email_verification_rejects_wrong_code(client, csrf):
    _register(client, csrf)
    r = client.post(VERIFY_CONFIRM, {"code": "000000"}, format="json", **csrf(client))
    assert r.status_code == 400
    assert r.json()["error"]["code"] == "invalid_otp"


def test_email_verification_requires_authentication(client):
    assert client.post(VERIFY_REQUEST).status_code == 401


def test_password_reset_flow(client, csrf, customer):
    r = client.post(RESET_REQUEST, {"email": customer.email}, format="json", **csrf(client))
    assert r.status_code == 200
    sent = mail.outbox[-1].body
    digits = "".join(ch for ch in sent.split("code is ")[1].split(".")[0] if ch.isdigit())
    confirm = client.post(
        RESET_CONFIRM,
        {"email": customer.email, "code": digits, "new_password": VALID_PASSWORD},
        format="json",
        **csrf(client),
    )
    assert confirm.status_code == 200
    customer.refresh_from_db()
    assert customer.check_password(VALID_PASSWORD)


def test_password_reset_request_is_enumeration_safe(client, csrf):
    r = client.post(RESET_REQUEST, {"email": "ghost@example.test"}, format="json", **csrf(client))
    assert r.status_code == 200
    assert len(mail.outbox) == 0


def test_password_reset_confirm_rejects_wrong_code(client, csrf, customer):
    client.post(RESET_REQUEST, {"email": customer.email}, format="json", **csrf(client))
    r = client.post(
        RESET_CONFIRM,
        {"email": customer.email, "code": "000000", "new_password": VALID_PASSWORD},
        format="json",
        **csrf(client),
    )
    assert r.status_code == 400
    customer.refresh_from_db()
    assert customer.check_password(TEST_PASSWORD)


def test_change_password_requires_current_password(auth_client, customer, csrf):
    r = auth_client.post(
        CHANGE_PASSWORD,
        {"current_password": "wrong", "new_password": VALID_PASSWORD},
        format="json",
        **csrf(auth_client),
    )
    assert r.status_code == 400
    assert r.json()["error"]["code"] == "invalid_current_password"


def test_change_password_succeeds_with_correct_current_password(auth_client, customer, csrf):
    r = auth_client.post(
        CHANGE_PASSWORD,
        {"current_password": TEST_PASSWORD, "new_password": VALID_PASSWORD},
        format="json",
        **csrf(auth_client),
    )
    assert r.status_code == 200
    customer.refresh_from_db()
    assert customer.check_password(VALID_PASSWORD)


def test_update_me_changes_full_name_only(auth_client, customer, csrf):
    r = auth_client.patch(
        ME,
        {"full_name": "Renamed", "email": "hacker@example.test"},
        format="json",
        **csrf(auth_client),
    )
    assert r.status_code == 200
    customer.refresh_from_db()
    assert customer.full_name == "Renamed"
    assert customer.email != "hacker@example.test"


def test_admin_user_list_requires_super_admin(client, do_login):
    do_login(client, CustomerFactory())
    assert client.get("/api/v1/auth/admin/users/").status_code == 403


def test_admin_user_list_returns_customers_and_sellers(
    client, do_login, admin_user, customer, seller
):
    do_login(client, admin_user)
    r = client.get("/api/v1/auth/admin/users/")
    assert r.status_code == 200
    emails = {u["email"] for u in r.json()["results"]}
    assert customer.email in emails and seller.email in emails
    assert admin_user.email not in emails
