from django.conf import settings
from django.middleware.csrf import get_token
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.exceptions import APIException
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.serializers import TokenRefreshSerializer
from rest_framework_simplejwt.tokens import RefreshToken

from apps.audit.services import AuditAction, hash_identifier, record_audit

from .authentication import enforce_csrf
from .serializers import CsrfSerializer, LoginSerializer, UserSerializer
from .services import (
    authenticate_credentials,
    clear_auth_cookies,
    clear_failed_logins,
    is_locked_out,
    issue_tokens,
    register_failed_login,
    set_auth_cookies,
)

_GENERIC_LOGIN_ERROR = "Invalid email or password."


class InvalidCredentials(APIException):
    status_code = status.HTTP_401_UNAUTHORIZED
    default_detail = _GENERIC_LOGIN_ERROR
    default_code = "invalid_credentials"
    error_code = "invalid_credentials"


class TooManyAttempts(APIException):
    status_code = status.HTTP_429_TOO_MANY_REQUESTS
    default_detail = "Too many failed attempts. Try again later."
    default_code = "too_many_attempts"
    error_code = "too_many_attempts"


class CsrfView(APIView):
    """Sets the CSRF cookie so the SPA can send X-CSRFToken on unsafe requests."""

    authentication_classes: list = []
    permission_classes = [AllowAny]

    @extend_schema(responses={200: CsrfSerializer}, auth=[])
    def get(self, request):
        get_token(request._request)
        return Response({"detail": "CSRF cookie set."})


class LoginView(APIView):
    authentication_classes: list = []
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"

    @extend_schema(request=LoginSerializer, responses={200: UserSerializer}, auth=[])
    def post(self, request):
        enforce_csrf(request)
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"]
        password = serializer.validated_data["password"]

        if is_locked_out(email):
            record_audit(
                AuditAction.LOGIN_LOCKED,
                metadata={"identifier": hash_identifier(email)},
                request=request,
            )
            raise TooManyAttempts()

        user = authenticate_credentials(email, password)
        if user is None:
            register_failed_login(email)
            record_audit(
                AuditAction.LOGIN_FAILED,
                metadata={"identifier": hash_identifier(email)},
                request=request,
            )
            raise InvalidCredentials()

        clear_failed_logins(email)
        access, refresh = issue_tokens(user)
        response = Response(UserSerializer(user).data)
        set_auth_cookies(response, access, refresh)
        record_audit(AuditAction.LOGIN_SUCCESS, actor=user, request=request)
        return response


class RefreshView(APIView):
    """Rotate the refresh token (old one is blacklisted) and issue a new access token."""

    authentication_classes: list = []
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"

    @extend_schema(request=None, responses={200: CsrfSerializer}, auth=[])
    def post(self, request):
        enforce_csrf(request)
        raw = request.COOKIES.get(settings.AUTH_REFRESH_COOKIE)
        serializer = TokenRefreshSerializer(data={"refresh": raw or ""})
        try:
            serializer.is_valid(raise_exception=True)
        except (TokenError, Exception):
            record_audit(AuditAction.TOKEN_REFRESH_FAILED, request=request)
            response = Response(
                {
                    "error": {
                        "code": "invalid_refresh",
                        "message": "Session expired. Please sign in again.",
                        "details": None,
                    }
                },
                status=status.HTTP_401_UNAUTHORIZED,
            )
            clear_auth_cookies(response)
            return response
        data = serializer.validated_data
        response = Response({"detail": "Session refreshed."})
        set_auth_cookies(response, data["access"], data.get("refresh"))
        return response


class LogoutView(APIView):
    """Revoke the refresh token (blacklist) and clear cookies. Idempotent."""

    authentication_classes: list = []
    permission_classes = [AllowAny]

    @extend_schema(request=None, responses={204: None}, auth=[])
    def post(self, request):
        enforce_csrf(request)
        raw = request.COOKIES.get(settings.AUTH_REFRESH_COOKIE)
        actor_id = ""
        if raw:
            try:
                token = RefreshToken(raw)
                actor_id = str(token.get("user_id", ""))
                token.blacklist()
            except TokenError:
                pass
        response = Response(status=status.HTTP_204_NO_CONTENT)
        clear_auth_cookies(response)
        if actor_id:
            record_audit(
                AuditAction.LOGOUT, target_type="user", target_id=actor_id, request=request
            )
        return response


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(responses={200: UserSerializer})
    def get(self, request):
        return Response(UserSerializer(request.user).data)
