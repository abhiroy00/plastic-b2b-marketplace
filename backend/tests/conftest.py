import pytest
from django.conf import settings
from django.core.cache import cache
from rest_framework.test import APIClient

from .factories import TEST_PASSWORD, AdminFactory, CustomerFactory, SellerFactory


@pytest.fixture(autouse=True)
def _clear_cache():
    cache.clear()
    yield
    cache.clear()


@pytest.fixture(autouse=True)
def _isolated_private_storage(tmp_path, settings):
    """Keep KYC/other private uploads out of the real local private_media/ tree."""
    settings.PRIVATE_MEDIA_ROOT = tmp_path / "private_media"
    from apps.core.storage import private_storage

    private_storage.location = str(settings.PRIVATE_MEDIA_ROOT)


@pytest.fixture
def client() -> APIClient:
    """Client with real CSRF enforcement, like a browser."""
    return APIClient(enforce_csrf_checks=True)


def csrf_headers(client: APIClient) -> dict:
    client.get("/api/v1/auth/csrf/")
    token = client.cookies[settings.CSRF_COOKIE_NAME].value
    return {"HTTP_X_CSRFTOKEN": token}


def login(client: APIClient, user, password: str = TEST_PASSWORD):
    return client.post(
        "/api/v1/auth/login/",
        {"email": user.email, "password": password},
        format="json",
        **csrf_headers(client),
    )


@pytest.fixture
def csrf():
    return csrf_headers


@pytest.fixture
def do_login():
    return login


@pytest.fixture
def customer(db):
    return CustomerFactory()


@pytest.fixture
def seller(db):
    return SellerFactory()


@pytest.fixture
def admin_user(db):
    return AdminFactory()


@pytest.fixture
def auth_client(client, customer, do_login):
    assert do_login(client, customer).status_code == 200
    return client


@pytest.fixture
def customer_with_org(db):
    """A customer user who owns a customer-type organisation (Phase 5+ tests need
    the organisation, not just the bare user)."""
    from apps.organizations.models import MembershipRole, OrganizationType
    from apps.organizations.services import add_member

    from .factories import CustomerFactory, OrganizationFactory

    user = CustomerFactory()
    org = OrganizationFactory(org_type=OrganizationType.CUSTOMER)
    add_member(org, user, MembershipRole.OWNER)
    return user, org


@pytest.fixture
def approved_seller(db):
    """A seller user whose organisation is already KYC-approved (Phase 3 state),
    so Phase 4+ tests can create listings without re-exercising the KYC flow."""
    from apps.organizations.models import MembershipRole, OrganizationType
    from apps.organizations.services import add_member
    from apps.sellers.models import SellerVerificationStatus
    from apps.sellers.services import get_or_create_seller_profile

    from .factories import OrganizationFactory, SellerFactory

    user = SellerFactory()
    org = OrganizationFactory(org_type=OrganizationType.SELLER)
    add_member(org, user, MembershipRole.OWNER)
    profile = get_or_create_seller_profile(org)
    profile.status = SellerVerificationStatus.APPROVED
    profile.save(update_fields=["status"])
    return user, profile
