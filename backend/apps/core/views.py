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

from .permissions import IsCustomer, IsSeller, IsSuperAdmin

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


def metrics_view(request) -> HttpResponse:
    """Prometheus metrics, reachable only inside the Docker network.

    Requests that arrived through the public reverse proxy (X-Forwarded-For set) get 404.
    """
    if request.META.get("HTTP_X_FORWARDED_FOR"):
        raise Http404
    return ExportToDjangoView(request)
