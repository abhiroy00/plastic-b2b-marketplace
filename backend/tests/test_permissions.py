import pytest

from .factories import AdminFactory, CustomerFactory, SellerFactory

pytestmark = pytest.mark.django_db

PORTALS = ["customer", "seller", "admin"]
FACTORY = {"customer": CustomerFactory, "seller": SellerFactory, "admin": AdminFactory}


@pytest.mark.parametrize("portal", PORTALS)
def test_anonymous_is_rejected_from_every_portal(client, portal):
    r = client.get(f"/api/v1/portals/{portal}/")
    assert r.status_code == 401


@pytest.mark.parametrize("portal", PORTALS)
@pytest.mark.parametrize("role", PORTALS)
def test_role_can_only_enter_its_own_portal(client, do_login, role, portal):
    do_login(client, FACTORY[role]())
    r = client.get(f"/api/v1/portals/{portal}/")
    if role == portal:
        assert r.status_code == 200
        assert r.json() == {"portal": portal, "access": True}
    else:
        assert r.status_code == 403
        assert r.json()["error"]["code"] == "permission_denied"


def test_cookie_authenticated_unsafe_requests_require_csrf(auth_client, csrf):
    auth_client.cookies.pop("pcm_csrf", None)
    blocked = auth_client.post("/api/v1/organizations/", {}, format="json")
    assert blocked.status_code == 403
    assert blocked.json()["error"]["code"] == "csrf_failed"
    # With a valid token the request reaches the view (read-only viewset -> 405).
    allowed = auth_client.post("/api/v1/organizations/", {}, format="json", **csrf(auth_client))
    assert allowed.status_code == 405


def test_role_is_not_user_controllable_via_api(auth_client, customer, csrf):
    # /auth/me/ allows updating full_name (Phase 2 account management) but the
    # serializer never exposes role, so it cannot be smuggled in even via PATCH.
    r = auth_client.patch(
        "/api/v1/auth/me/", {"role": "super_admin"}, format="json", **csrf(auth_client)
    )
    assert r.status_code == 200
    customer.refresh_from_db()
    assert customer.role == "customer"


def test_docs_and_schema_are_not_public_by_default(client):
    assert client.get("/api/v1/schema/").status_code == 401
    assert client.get("/api/v1/docs/").status_code == 401


def test_docs_forbidden_for_non_admin(client, do_login):
    do_login(client, CustomerFactory())
    assert client.get("/api/v1/schema/").status_code == 403


def test_super_admin_can_read_openapi_schema(client, do_login):
    do_login(client, AdminFactory())
    r = client.get("/api/v1/schema/?format=json")
    assert r.status_code == 200
    paths = r.json()["paths"]
    for p in ("/api/v1/health/", "/api/v1/ready/", "/api/v1/auth/login/", "/api/v1/auth/me/"):
        assert p in paths
    assert client.get("/api/v1/docs/").status_code == 200


def test_docs_public_when_enabled_for_development(client, settings):
    settings.API_DOCS_PUBLIC = True
    assert client.get("/api/v1/docs/").status_code == 200
