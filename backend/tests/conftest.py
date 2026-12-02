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
