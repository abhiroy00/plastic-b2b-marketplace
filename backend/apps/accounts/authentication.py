from django.conf import settings
from drf_spectacular.extensions import OpenApiAuthenticationExtension
from rest_framework.authentication import CSRFCheck
from rest_framework.exceptions import PermissionDenied
from rest_framework_simplejwt.authentication import JWTAuthentication

SAFE_METHODS = ("GET", "HEAD", "OPTIONS", "TRACE")


def enforce_csrf(request) -> None:
    """Run Django's CSRF check for cookie-authenticated, state-changing requests."""
    check = CSRFCheck(lambda req: None)
    check.process_request(request)
    reason = check.process_view(request, None, (), {})
    if reason:
        exc = PermissionDenied("CSRF validation failed.")
        exc.error_code = "csrf_failed"
        raise exc


class CookieJWTAuthentication(JWTAuthentication):
    """Authenticate from the HttpOnly access-token cookie.

    Because the browser attaches the cookie automatically, every unsafe method is
    CSRF-checked. No Authorization header is accepted; tokens never appear in JS.
    """

    def authenticate(self, request):
        raw_token = request.COOKIES.get(settings.AUTH_ACCESS_COOKIE)
        if not raw_token:
            return None
        validated = self.get_validated_token(raw_token)
        user = self.get_user(validated)
        if request.method not in SAFE_METHODS:
            enforce_csrf(request)
        return user, validated


class CookieJWTScheme(OpenApiAuthenticationExtension):
    target_class = "apps.accounts.authentication.CookieJWTAuthentication"
    name = "cookieAuth"

    def get_security_definition(self, auto_schema):
        return {"type": "apiKey", "in": "cookie", "name": settings.AUTH_ACCESS_COOKIE}
