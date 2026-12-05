from django.conf import settings
from django.middleware.csrf import get_token
from drf_spectacular.utils import extend_schema
from rest_framework import generics, status
from rest_framework.exceptions import APIException
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.serializers import TokenRefreshSerializer
from rest_framework_simplejwt.tokens import RefreshToken

from apps.audit.services import AuditAction, hash_identifier, record_audit
from apps.core.permissions import IsSuperAdmin

from .authentication import enforce_csrf
from .models import Role, User
from .serializers import (
    AdminUserSerializer,
    ChangePasswordSerializer,
    ConfirmOTPSerializer,
    CsrfSerializer,
    LoginSerializer,
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
    RegisterSerializer,
    UpdateMeSerializer,
    UserSerializer,
)
from .services import (
    authenticate_credentials,
    change_password,
    clear_auth_cookies,
    clear_failed_logins,
    confirm_email_verification,
    confirm_password_reset,
    is_locked_out,
    issue_tokens,
    register_account,
    register_failed_login,
    send_email_verification_otp,
    send_password_reset_otp,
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

    @extend_schema(request=UpdateMeSerializer, responses={200: UserSerializer})
    def patch(self, request):
        serializer = UpdateMeSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        record_audit(
            AuditAction.PROFILE_UPDATED,
            actor=request.user,
            target_type="user",
            target_id=str(request.user.id),
            request=request,
        )
        return Response(UserSerializer(request.user).data)


class RegisterView(APIView):
    """Customer/seller self-registration. Creates the account, its organisation,
    signs the caller in immediately, and sends an email verification code."""

    authentication_classes: list = []
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "register"

    @extend_schema(request=RegisterSerializer, responses={201: UserSerializer}, auth=[])
    def post(self, request):
        enforce_csrf(request)
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = register_account(**serializer.validated_data)
        send_email_verification_otp(user)
        access, refresh = issue_tokens(user)
        response = Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)
        set_auth_cookies(response, access, refresh)
        record_audit(
            AuditAction.REGISTER,
            actor=user,
            target_type="user",
            target_id=str(user.id),
            request=request,
        )
        return response


class RequestEmailVerificationView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "otp"

    @extend_schema(request=None, responses={200: CsrfSerializer})
    def post(self, request):
        if request.user.email_verified_at is not None:
            return Response({"detail": "Email already verified."})
        send_email_verification_otp(request.user)
        record_audit(AuditAction.EMAIL_VERIFICATION_REQUESTED, actor=request.user, request=request)
        return Response({"detail": "Verification code sent."})


class InvalidOtp(APIException):
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = "Invalid or expired code."
    default_code = "invalid_otp"
    error_code = "invalid_otp"


class ConfirmEmailVerificationView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "otp"

    @extend_schema(request=ConfirmOTPSerializer, responses={200: UserSerializer})
    def post(self, request):
        serializer = ConfirmOTPSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        if not confirm_email_verification(request.user, serializer.validated_data["code"]):
            raise InvalidOtp()
        record_audit(AuditAction.EMAIL_VERIFIED, actor=request.user, request=request)
        return Response(UserSerializer(request.user).data)


class PasswordResetRequestView(APIView):
    """Always returns 200 with the same message, whether or not the email exists."""

    authentication_classes: list = []
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "otp"
    _GENERIC_RESPONSE = "If an account exists for this email, a reset code has been sent."

    @extend_schema(request=PasswordResetRequestSerializer, responses={200: CsrfSerializer}, auth=[])
    def post(self, request):
        enforce_csrf(request)
        serializer = PasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        send_password_reset_otp(serializer.validated_data["email"])
        record_audit(
            AuditAction.PASSWORD_RESET_REQUESTED,
            metadata={"identifier": hash_identifier(serializer.validated_data["email"])},
            request=request,
        )
        return Response({"detail": self._GENERIC_RESPONSE})


class PasswordResetConfirmView(APIView):
    authentication_classes: list = []
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "otp"

    @extend_schema(request=PasswordResetConfirmSerializer, responses={200: CsrfSerializer}, auth=[])
    def post(self, request):
        enforce_csrf(request)
        serializer = PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        if not confirm_password_reset(data["email"], data["code"], data["new_password"]):
            raise InvalidOtp()
        record_audit(
            AuditAction.PASSWORD_RESET_COMPLETED,
            metadata={"identifier": hash_identifier(data["email"])},
            request=request,
        )
        return Response({"detail": "Password reset. You can now sign in."})


class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "otp"

    @extend_schema(request=ChangePasswordSerializer, responses={200: CsrfSerializer})
    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data, context={"user": request.user})
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        if not change_password(request.user, data["current_password"], data["new_password"]):
            exc = APIException("Current password is incorrect.")
            exc.status_code = status.HTTP_400_BAD_REQUEST
            exc.error_code = "invalid_current_password"
            raise exc
        record_audit(AuditAction.PASSWORD_CHANGED, actor=request.user, request=request)
        return Response({"detail": "Password changed."})


class AdminUserListView(generics.ListAPIView):
    """Super Admin read-only directory of customer/seller accounts (Phase 2)."""

    permission_classes = [IsSuperAdmin]
    serializer_class = AdminUserSerializer
    filterset_fields = ["role", "is_active"]
    ordering_fields = ["created_at", "email"]
    ordering = ["-created_at"]
    queryset = User.objects.filter(role__in=[Role.CUSTOMER, Role.SELLER])
