import pytest
from django.conf import settings
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken

from .factories import TEST_PASSWORD, CustomerFactory

pytestmark = pytest.mark.django_db

LOGIN = "/api/v1/auth/login/"
REFRESH = "/api/v1/auth/refresh/"
LOGOUT = "/api/v1/auth/logout/"
ME = "/api/v1/auth/me/"


def test_login_sets_httponly_cookies_and_returns_no_tokens(client, customer, do_login):
    r = do_login(client, customer)
    assert r.status_code == 200
    body = r.json()
    assert body["public_id"] == customer.public_id
    assert body["role"] == "customer"
    assert body["portals"] == ["customer"]
    assert "access" not in body and "refresh" not in body and "token" not in str(body).lower()
    access = r.cookies[settings.AUTH_ACCESS_COOKIE]
    refresh = r.cookies[settings.AUTH_REFRESH_COOKIE]
    assert access["httponly"] and refresh["httponly"]
    assert access["samesite"] == "Lax"
    assert refresh["path"] == settings.AUTH_REFRESH_COOKIE_PATH


def test_login_is_case_insensitive_on_email(client, customer, csrf):
    r = client.post(
        LOGIN,
        {"email": customer.email.upper(), "password": TEST_PASSWORD},
        format="json",
        **csrf(client),
    )
    assert r.status_code == 200


def test_wrong_password_and_unknown_email_are_indistinguishable(client, customer, csrf):
    h = csrf(client)
    wrong_pw = client.post(LOGIN, {"email": customer.email, "password": "nope"}, format="json", **h)
    unknown = client.post(
        LOGIN, {"email": "ghost@example.test", "password": "nope"}, format="json", **h
    )
    assert wrong_pw.status_code == unknown.status_code == 401
    assert wrong_pw.json()["error"]["code"] == unknown.json()["error"]["code"]
    assert wrong_pw.json()["error"]["message"] == unknown.json()["error"]["message"]


def test_inactive_user_cannot_log_in(client, csrf):
    user = CustomerFactory(is_active=False)
    r = client.post(
        LOGIN, {"email": user.email, "password": TEST_PASSWORD}, format="json", **csrf(client)
    )
    assert r.status_code == 401
    assert r.json()["error"]["code"] == "invalid_credentials"


def test_login_requires_csrf_token(client, customer):
    r = client.post(LOGIN, {"email": customer.email, "password": TEST_PASSWORD}, format="json")
    assert r.status_code == 403
    assert r.json()["error"]["code"] == "csrf_failed"


def test_login_validation_error_uses_error_envelope(client, csrf):
    r = client.post(LOGIN, {"email": "not-an-email"}, format="json", **csrf(client))
    assert r.status_code == 400
    err = r.json()["error"]
    assert err["code"] == "validation_error"
    assert "email" in err["details"] and "password" in err["details"]
    assert err["request_id"]


def test_account_lockout_after_repeated_failures(client, customer, csrf, settings):
    settings.LOGIN_MAX_FAILED_ATTEMPTS = 3
    h = csrf(client)
    for _ in range(3):
        r = client.post(LOGIN, {"email": customer.email, "password": "bad"}, format="json", **h)
        assert r.status_code == 401
    # Even the correct password is refused while locked out.
    r = client.post(LOGIN, {"email": customer.email, "password": TEST_PASSWORD}, format="json", **h)
    assert r.status_code == 429
    assert r.json()["error"]["code"] == "too_many_attempts"


def test_lockout_applies_to_unknown_emails_too(client, csrf, settings):
    settings.LOGIN_MAX_FAILED_ATTEMPTS = 2
    h = csrf(client)
    codes = [
        client.post(
            LOGIN, {"email": "x@example.test", "password": "p"}, format="json", **h
        ).status_code
        for _ in range(3)
    ]
    assert codes == [401, 401, 429]


def test_successful_login_resets_failure_counter(client, customer, csrf, settings):
    settings.LOGIN_MAX_FAILED_ATTEMPTS = 3
    h = csrf(client)
    for _ in range(2):
        client.post(LOGIN, {"email": customer.email, "password": "bad"}, format="json", **h)
    ok = client.post(
        LOGIN, {"email": customer.email, "password": TEST_PASSWORD}, format="json", **h
    )
    assert ok.status_code == 200
    bad = client.post(LOGIN, {"email": customer.email, "password": "bad"}, format="json", **h)
    assert bad.status_code == 401


def test_login_endpoint_is_rate_limited(client, customer, csrf, settings):
    from rest_framework.throttling import ScopedRateThrottle

    h = csrf(client)
    ScopedRateThrottle.THROTTLE_RATES = {**ScopedRateThrottle.THROTTLE_RATES, "login": "2/min"}
    try:
        codes = [
            client.post(
                LOGIN, {"email": f"u{i}@example.test", "password": "x"}, format="json", **h
            ).status_code
            for i in range(4)
        ]
    finally:
        ScopedRateThrottle.THROTTLE_RATES = settings.REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]
    assert 429 in codes


def test_me_requires_authentication(client):
    r = client.get(ME)
    assert r.status_code == 401
    assert r.json()["error"]["code"] == "not_authenticated"


def test_me_returns_only_safe_identity_fields(auth_client, customer):
    r = auth_client.get(ME)
    assert r.status_code == 200
    assert set(r.json()) == {"public_id", "email", "full_name", "role", "portals", "email_verified"}
    assert "password" not in r.content.decode()


def test_tampered_access_token_is_rejected(client, customer, do_login):
    do_login(client, customer)
    client.cookies[settings.AUTH_ACCESS_COOKIE] = (
        client.cookies[settings.AUTH_ACCESS_COOKIE].value + "x"
    )
    assert client.get(ME).status_code == 401


def test_authorization_header_is_not_accepted(client, customer, do_login):
    do_login(client, customer)
    token = client.cookies[settings.AUTH_ACCESS_COOKIE].value
    fresh = type(client)(enforce_csrf_checks=True)
    assert fresh.get(ME, HTTP_AUTHORIZATION=f"Bearer {token}").status_code == 401


def test_refresh_rotates_and_blacklists_old_token(client, customer, do_login, csrf):
    do_login(client, customer)
    old_refresh = client.cookies[settings.AUTH_REFRESH_COOKIE].value
    r = client.post(REFRESH, **csrf(client))
    assert r.status_code == 200
    new_refresh = client.cookies[settings.AUTH_REFRESH_COOKIE].value
    assert new_refresh != old_refresh
    assert BlacklistedToken.objects.count() == 1
    assert client.get(ME).status_code == 200

    # Replaying the rotated-out token fails.
    client.cookies[settings.AUTH_REFRESH_COOKIE] = old_refresh
    replay = client.post(REFRESH, **csrf(client))
    assert replay.status_code == 401
    assert replay.json()["error"]["code"] == "invalid_refresh"


def test_refresh_without_cookie_is_401(client, csrf):
    assert client.post(REFRESH, **csrf(client)).status_code == 401


def test_refresh_requires_csrf(client, customer, do_login):
    do_login(client, customer)
    client.cookies.pop(settings.CSRF_COOKIE_NAME, None)
    assert client.post(REFRESH).status_code == 403


def test_logout_revokes_refresh_token_and_clears_cookies(client, customer, do_login, csrf):
    do_login(client, customer)
    refresh = client.cookies[settings.AUTH_REFRESH_COOKIE].value
    r = client.post(LOGOUT, **csrf(client))
    assert r.status_code == 204
    assert r.cookies[settings.AUTH_ACCESS_COOKIE].value == ""
    assert BlacklistedToken.objects.count() == 1
    client.cookies[settings.AUTH_REFRESH_COOKIE] = refresh
    assert client.post(REFRESH, **csrf(client)).status_code == 401


def test_logout_is_idempotent_without_session(client, csrf):
    assert client.post(LOGOUT, **csrf(client)).status_code == 204


def test_deactivated_user_loses_access(client, customer, do_login):
    do_login(client, customer)
    customer.is_active = False
    customer.save()
    assert client.get(ME).status_code == 401
