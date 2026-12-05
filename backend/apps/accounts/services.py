import hashlib
import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib.auth import authenticate
from django.core.cache import cache
from django.db import transaction
from django.utils import timezone
from rest_framework_simplejwt.tokens import RefreshToken

from .models import EmailOTP, OTPPurpose, Role, User
from .tasks import send_account_email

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


# --- Registration --------------------------------------------------------------


@transaction.atomic
def register_account(
    *, email: str, password: str, full_name: str, role: str, organization_name: str
) -> User:
    """Create a customer or seller account plus its owning organisation.

    Admin accounts are never self-registered. The caller's serializer already
    validated the password against AUTH_PASSWORD_VALIDATORS.
    """
    from apps.organizations.models import Organization, OrganizationType
    from apps.organizations.services import add_member

    org_type = OrganizationType.CUSTOMER if role == Role.CUSTOMER else OrganizationType.SELLER
    user = User.objects.create_user(
        email=email.strip().lower(), password=password, role=role, full_name=full_name
    )
    org = Organization.objects.create(name=organization_name.strip(), org_type=org_type)
    add_member(org, user, "owner")
    return user


# --- Email OTP (verification + password reset) ---------------------------------


def _otp_hash(user_id, purpose: str, code: str) -> str:
    return hashlib.sha256(f"{user_id}:{purpose}:{code}".encode()).hexdigest()


def _resend_cooldown_key(user_id, purpose: str) -> str:
    return f"otp_cooldown:{purpose}:{user_id}"


def can_request_otp(user, purpose: str) -> bool:
    return cache.get(_resend_cooldown_key(user.id, purpose)) is None


@transaction.atomic
def issue_otp(user, purpose: str) -> str:
    """Create a fresh OTP, invalidate any unconsumed ones for the same purpose, return the code."""
    EmailOTP.objects.filter(user=user, purpose=purpose, consumed_at__isnull=True).update(
        consumed_at=timezone.now()
    )
    code = f"{secrets.randbelow(10**settings.OTP_LENGTH):0{settings.OTP_LENGTH}d}"
    EmailOTP.objects.create(
        user=user,
        purpose=purpose,
        code_hash=_otp_hash(user.id, purpose, code),
        expires_at=timezone.now() + timedelta(seconds=settings.OTP_TTL_SECONDS),
    )
    cache.set(_resend_cooldown_key(user.id, purpose), True, settings.OTP_RESEND_COOLDOWN_SECONDS)
    return code


def verify_otp(user, purpose: str, code: str) -> bool:
    """Consume the latest unexpired OTP for (user, purpose) if ``code`` matches."""
    otp = (
        EmailOTP.objects.filter(user=user, purpose=purpose, consumed_at__isnull=True)
        .order_by("-created_at")
        .first()
    )
    if otp is None or otp.expires_at < timezone.now():
        return False
    if otp.attempts >= settings.OTP_MAX_ATTEMPTS:
        return False
    if otp.code_hash != _otp_hash(user.id, purpose, code):
        otp.attempts += 1
        otp.save(update_fields=["attempts"])
        return False
    otp.consumed_at = timezone.now()
    otp.save(update_fields=["consumed_at"])
    return True


def send_email_verification_otp(user) -> None:
    code = issue_otp(user, OTPPurpose.EMAIL_VERIFY)
    send_account_email.delay(
        user.email,
        "Verify your email - Plastic B2B Marketplace",
        f"Your email verification code is {code}. It expires in "
        f"{settings.OTP_TTL_SECONDS // 60} minutes. "
        "If you did not request this, ignore this email.",
    )


def confirm_email_verification(user, code: str) -> bool:
    if verify_otp(user, OTPPurpose.EMAIL_VERIFY, code):
        user.email_verified_at = timezone.now()
        user.save(update_fields=["email_verified_at"])
        return True
    return False


def send_password_reset_otp(email: str) -> None:
    """Enumeration-safe: silently no-ops if the email does not match an active account."""
    user = User.objects.filter(email__iexact=email.strip(), is_active=True).first()
    if user is None:
        return
    code = issue_otp(user, OTPPurpose.PASSWORD_RESET)
    send_account_email.delay(
        user.email,
        "Reset your password - Plastic B2B Marketplace",
        f"Your password reset code is {code}. It expires in "
        f"{settings.OTP_TTL_SECONDS // 60} minutes. "
        "If you did not request this, ignore this email.",
    )


def confirm_password_reset(email: str, code: str, new_password: str) -> bool:
    user = User.objects.filter(email__iexact=email.strip(), is_active=True).first()
    if user is None:
        _DUMMY_HASH_USER.check_password(new_password)
        return False
    if not verify_otp(user, OTPPurpose.PASSWORD_RESET, code):
        return False
    user.set_password(new_password)
    user.save(update_fields=["password"])
    return True


def change_password(user, current_password: str, new_password: str) -> bool:
    if not user.check_password(current_password):
        return False
    user.set_password(new_password)
    user.save(update_fields=["password"])
    return True
