from drf_spectacular.utils import extend_schema
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.permissions import IsSeller, IsSuperAdmin
from apps.orders.selectors import orders_for_admin, orders_for_seller
from apps.sellers.selectors import seller_organization_for_user
from apps.sellers.services import get_or_create_seller_profile

from .selectors import admin_platform_kpis, kpis_for_orders
from .serializers import AdminKpisSerializer, OrderKpisSerializer
from .services import orders_csv_for_admin, orders_csv_for_seller


def _caller_seller_profile(user):
    organization = seller_organization_for_user(user)
    if organization is None:
        raise DRFValidationError(
            {"detail": "No seller organisation found for this account."}, code="not_found"
        )
    return get_or_create_seller_profile(organization)


class AdminKpisView(APIView):
    """FR-ADM-01: platform-wide KPI dashboard data for Recharts."""

    permission_classes = [IsSuperAdmin]

    @extend_schema(responses={200: AdminKpisSerializer})
    def get(self, request):
        data = {**kpis_for_orders(orders_for_admin()), **admin_platform_kpis()}
        return Response(AdminKpisSerializer(data).data)


class AdminOrdersExportView(APIView):
    """FR-ADM-01: CSV export of every order, for offline reporting."""

    permission_classes = [IsSuperAdmin]

    @extend_schema(responses={200: None})
    def get(self, request):
        return orders_csv_for_admin(orders_for_admin())


class SellerKpisView(APIView):
    """FR-ADM-01 (seller-scoped): the seller's own sales report KPIs."""

    permission_classes = [IsSeller]

    @extend_schema(responses={200: OrderKpisSerializer})
    def get(self, request):
        profile = _caller_seller_profile(request.user)
        data = kpis_for_orders(orders_for_seller(profile))
        return Response(OrderKpisSerializer(data).data)


class SellerOrdersExportView(APIView):
    """FR-ADM-01 (seller-scoped): CSV export of the seller's own orders only."""

    permission_classes = [IsSeller]

    @extend_schema(responses={200: None})
    def get(self, request):
        profile = _caller_seller_profile(request.user)
        return orders_csv_for_seller(orders_for_seller(profile))
