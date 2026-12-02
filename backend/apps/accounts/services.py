import hashlib

from django.conf import settings
from django.contrib.auth import authenticate
from django.core.cache import cache
from rest_framework_simplejwt.tokens import RefreshToken

from .models import User

# Verifying a password against this hash keeps response time similar whether or not
# the account exists (account-enumeration protection).
_DUMMY_HASH_USER = User(email="nobody@invalid.example")
_DUMMY_HASH_USER.set_password("not-a-real-password")


def _attempt_key(email: str) -> str:
    return "login_fail:" + hashlib.sha256(email.strip().lower().encode()).hexdigest()


def is_locked_out(email: str) -> bool:
    return int(cache.get(_attempt_key(email), 0)) >= settings.LOGIN_MAX_FAILED_ATTEMPTS


def register_failed_login(email: str) -> None:
    key = _attempt_key(email)
    cache.add(key, 0, settings.LOGIN_LOCKOUT_SECONDS)
    try:
        cache.incr(key)
    except ValueError:
        cache.set(key, 1, settings.LOGIN_LOCKOUT_SECONDS)


def clear_failed_logins(email: str) -> None:
    cache.delete(_attempt_key(email))


def authenticate_credentials(email: str, password: str) -> User | None:
    """Return the active user for valid credentials, else None (same cost either way)."""
    user = authenticate(email=email.strip().lower(), password=password)
    if user is None:
        _DUMMY_HASH_USER.check_password(password)
        return None
    return user if user.is_active else None


def issue_tokens(user: User) -> tuple[str, str]:
    refresh = RefreshToken.for_user(user)
    return str(refresh.access_token), str(refresh)


def set_auth_cookies(response, access: str, refresh: str | None = None) -> None:
    common = {
        "httponly": True,
        "secure": settings.AUTH_COOKIE_SECURE,
        "samesite": settings.AUTH_COOKIE_SAMESITE,
    }
    response.set_cookie(
        settings.AUTH_ACCESS_COOKIE,
        access,
        max_age=int(settings.SIMPLE_JWT["ACCESS_TOKEN_LIFETIME"].total_seconds()),
        path="/",
        **common,
    )
    if refresh is not None:
        response.set_cookie(
            settings.AUTH_REFRESH_COOKIE,
            refresh,
            max_age=int(settings.SIMPLE_JWT["REFRESH_TOKEN_LIFETIME"].total_seconds()),
            path=settings.AUTH_REFRESH_COOKIE_PATH,
            **common,
        )


def clear_auth_cookies(response) -> None:
    response.delete_cookie(
        settings.AUTH_ACCESS_COOKIE, path="/", samesite=settings.AUTH_COOKIE_SAMESITE
    )
    response.delete_cookie(
        settings.AUTH_REFRESH_COOKIE,
        path=settings.AUTH_REFRESH_COOKIE_PATH,
        samesite=settings.AUTH_COOKIE_SAMESITE,
    )
