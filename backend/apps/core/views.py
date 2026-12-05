import logging

from django.core.cache import cache
from django.db import connection
from django.http import Http404, HttpResponse
from django_prometheus.exports import ExportToDjangoView
from drf_spectacular.utils import OpenApiResponse, extend_schema, inline_serializer
from rest_framework import serializers, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.services import AuditAction, record_audit

from .models import PlatformSetting
from .permissions import IsCustomer, IsSeller, IsSuperAdmin
from .serializers import PlatformSettingSerializer, UpsertPlatformSettingSerializer

logger = logging.getLogger(__name__)

_StatusSerializer = inline_serializer("Status", {"status": serializers.CharField()})


class HealthView(APIView):
    """Liveness: the process is up. Touches no dependencies."""

    authentication_classes: list = []
    permission_classes = [AllowAny]
    throttle_classes: list = []

    @extend_schema(responses={200: _StatusSerializer}, auth=[])
    def get(self, request):
        return Response({"status": "ok"})


class ReadyView(APIView):
    """Readiness: database and cache respond. Reports pass/fail only, no details."""

    authentication_classes: list = []
    permission_classes = [AllowAny]
    throttle_classes: list = []

    @extend_schema(
        responses={
            200: _StatusSerializer,
            503: OpenApiResponse(description="A dependency is unavailable"),
        },
        auth=[],
    )
    def get(self, request):
        checks = {"database": self._check_database(), "cache": self._check_cache()}
        ok = all(v == "ok" for v in checks.values())
        return Response(
            {"status": "ready" if ok else "unavailable", "checks": checks},
            status=status.HTTP_200_OK if ok else status.HTTP_503_SERVICE_UNAVAILABLE,
        )

    @staticmethod
    def _check_database() -> str:
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()
            return "ok"
        except Exception:
            logger.warning("Readiness: database check failed")
            return "fail"

    @staticmethod
    def _check_cache() -> str:
        try:
            cache.set("readiness-probe", "1", 10)
            return "ok" if cache.get("readiness-probe") == "1" else "fail"
        except Exception:
            logger.warning("Readiness: cache check failed")
            return "fail"


class _PortalAccessView(APIView):
    """Authorisation probe for a portal. Real portal APIs arrive in later phases."""

    portal = ""

    @extend_schema(
        responses={
            200: inline_serializer(
                "PortalAccess",
                {"portal": serializers.CharField(), "access": serializers.BooleanField()},
            )
        }
    )
    def get(self, request):
        return Response({"portal": self.portal, "access": True})


class CustomerPortalAccessView(_PortalAccessView):
    permission_classes = [IsCustomer]
    portal = "customer"


class SellerPortalAccessView(_PortalAccessView):
    permission_classes = [IsSeller]
    portal = "seller"


class AdminPortalAccessView(_PortalAccessView):
    permission_classes = [IsSuperAdmin]
    portal = "admin"


class AdminPlatformSettingsListView(APIView):
    """FR-ADM-03: every generic platform setting (GST/commission have their
    own typed endpoint in ``apps.payments`` - see D-02/D-04)."""

    permission_classes = [IsSuperAdmin]

    @extend_schema(responses={200: PlatformSettingSerializer(many=True)})
    def get(self, request):
        settings_qs = PlatformSetting.objects.order_by("key")
        return Response(PlatformSettingSerializer(settings_qs, many=True).data)


class AdminPlatformSettingUpsertView(APIView):
    """Creates or updates one platform setting by key. Never store secrets
    here (the model's own docstring) - this is for business-configurable
    values, not credentials."""

    permission_classes = [IsSuperAdmin]

    @extend_schema(
        request=UpsertPlatformSettingSerializer, responses={200: PlatformSettingSerializer}
    )
    def put(self, request, key):
        serializer = UpsertPlatformSettingSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        setting, _ = PlatformSetting.objects.update_or_create(
            key=key, defaults=serializer.validated_data
        )
        cache.delete(f"platform_setting:{key}")
        record_audit(
            AuditAction.PLATFORM_SETTINGS_UPDATED,
            actor=request.user,
            target_type="platform_setting",
            target_id=key,
            metadata={"value": serializer.validated_data["value"]},
            request=request,
        )
        return Response(PlatformSettingSerializer(setting).data)


def metrics_view(request) -> HttpResponse:
    """Prometheus metrics, reachable only inside the Docker network.

    Requests that arrived through the public reverse proxy (X-Forwarded-For set) get 404.
    """
    if request.META.get("HTTP_X_FORWARDED_FOR"):
        raise Http404
    return ExportToDjangoView(request)
