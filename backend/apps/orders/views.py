from django.core.exceptions import ValidationError as DjangoValidationError
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import generics
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.services import AuditAction, record_audit
from apps.core.permissions import IsCustomer, IsSeller, IsSuperAdmin
from apps.organizations.selectors import customer_organization_for_user
from apps.sellers.selectors import seller_organization_for_user
from apps.sellers.services import get_or_create_seller_profile

from .models import Order
from .selectors import orders_for_admin, orders_for_customer, orders_for_seller
from .serializers import (
    AdminOrderSerializer,
    CancelOrderSerializer,
    CustomerOrderSerializer,
    PaymentFailedSerializer,
    SellerOrderSerializer,
)
from .services import cancel_order, mark_payment_confirmed, mark_payment_failed, retry_payment


def _caller_seller_profile(user):
    organization = seller_organization_for_user(user)
    if organization is None:
        raise DRFValidationError(
            {"detail": "No seller organisation found for this account."}, code="not_found"
        )
    return get_or_create_seller_profile(organization)


def _caller_customer_organization(user):
    organization = customer_organization_for_user(user)
    if organization is None:
        raise DRFValidationError(
            {"detail": "No customer organisation found for this account."}, code="not_found"
        )
    return organization


class CustomerOrderListView(generics.ListAPIView):
    permission_classes = [IsCustomer]
    serializer_class = CustomerOrderSerializer
    ordering = ["-created_at"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Order.objects.none()
        return orders_for_customer(_caller_customer_organization(self.request.user))


def _owned_customer_order(user, pk) -> Order:
    return get_object_or_404(orders_for_customer(_caller_customer_organization(user)), pk=pk)


class CustomerOrderDetailView(APIView):
    permission_classes = [IsCustomer]

    @extend_schema(responses={200: CustomerOrderSerializer})
    def get(self, request, pk):
        return Response(CustomerOrderSerializer(_owned_customer_order(request.user, pk)).data)


class CustomerCancelOrderView(APIView):
    permission_classes = [IsCustomer]

    @extend_schema(request=CancelOrderSerializer, responses={200: CustomerOrderSerializer})
    def post(self, request, pk):
        order = _owned_customer_order(request.user, pk)
        serializer = CancelOrderSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            order = cancel_order(
                order, actor=request.user, reason=serializer.validated_data["reason"]
            )
        except DjangoValidationError as exc:
            raise DRFValidationError({"detail": exc.messages}, code="invalid_state") from exc
        record_audit(
            AuditAction.ORDER_CANCELLED,
            actor=request.user,
            target_type="order",
            target_id=str(order.id),
            request=request,
        )
        return Response(CustomerOrderSerializer(order).data)


class SellerOrderListView(generics.ListAPIView):
    permission_classes = [IsSeller]
    serializer_class = SellerOrderSerializer
    ordering = ["-created_at"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Order.objects.none()
        return orders_for_seller(_caller_seller_profile(self.request.user))


class SellerOrderDetailView(APIView):
    permission_classes = [IsSeller]

    @extend_schema(responses={200: SellerOrderSerializer})
    def get(self, request, pk):
        order = get_object_or_404(orders_for_seller(_caller_seller_profile(request.user)), pk=pk)
        return Response(SellerOrderSerializer(order).data)


class AdminOrderListView(generics.ListAPIView):
    permission_classes = [IsSuperAdmin]
    serializer_class = AdminOrderSerializer
    filterset_fields = ["status", "customer_organization", "seller_profile"]
    ordering_fields = ["created_at"]
    ordering = ["-created_at"]
    queryset = orders_for_admin()


class AdminOrderDetailView(generics.RetrieveAPIView):
    permission_classes = [IsSuperAdmin]
    serializer_class = AdminOrderSerializer
    queryset = orders_for_admin()


class AdminCancelOrderView(APIView):
    permission_classes = [IsSuperAdmin]

    @extend_schema(request=CancelOrderSerializer, responses={200: AdminOrderSerializer})
    def post(self, request, pk):
        order = get_object_or_404(Order, pk=pk)
        serializer = CancelOrderSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            order = cancel_order(
                order, actor=request.user, reason=serializer.validated_data["reason"]
            )
        except DjangoValidationError as exc:
            raise DRFValidationError({"detail": exc.messages}, code="invalid_state") from exc
        record_audit(
            AuditAction.ORDER_CANCELLED,
            actor=request.user,
            target_type="order",
            target_id=str(order.id),
            request=request,
        )
        return Response(AdminOrderSerializer(order).data)


class AdminConfirmPaymentView(APIView):
    """Manual for now - automated settlement arrives with Razorpay in Phase 9."""

    permission_classes = [IsSuperAdmin]

    @extend_schema(request=None, responses={200: AdminOrderSerializer})
    def post(self, request, pk):
        order = get_object_or_404(Order, pk=pk)
        try:
            order = mark_payment_confirmed(order, actor=request.user)
        except DjangoValidationError as exc:
            raise DRFValidationError({"detail": exc.messages}, code="invalid_state") from exc
        record_audit(
            AuditAction.ORDER_PAYMENT_CONFIRMED,
            actor=request.user,
            target_type="order",
            target_id=str(order.id),
            request=request,
        )
        return Response(AdminOrderSerializer(order).data)


class AdminFailPaymentView(APIView):
    permission_classes = [IsSuperAdmin]

    @extend_schema(request=PaymentFailedSerializer, responses={200: AdminOrderSerializer})
    def post(self, request, pk):
        order = get_object_or_404(Order, pk=pk)
        serializer = PaymentFailedSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            order = mark_payment_failed(
                order, actor=request.user, reason=serializer.validated_data["reason"]
            )
        except DjangoValidationError as exc:
            raise DRFValidationError({"detail": exc.messages}, code="invalid_state") from exc
        record_audit(
            AuditAction.ORDER_PAYMENT_FAILED,
            actor=request.user,
            target_type="order",
            target_id=str(order.id),
            request=request,
        )
        return Response(AdminOrderSerializer(order).data)


class AdminRetryPaymentView(APIView):
    permission_classes = [IsSuperAdmin]

    @extend_schema(request=None, responses={200: AdminOrderSerializer})
    def post(self, request, pk):
        order = get_object_or_404(Order, pk=pk)
        try:
            order = retry_payment(order, actor=request.user)
        except DjangoValidationError as exc:
            raise DRFValidationError({"detail": exc.messages}, code="invalid_state") from exc
        record_audit(
            AuditAction.ORDER_PAYMENT_RETRY,
            actor=request.user,
            target_type="order",
            target_id=str(order.id),
            request=request,
        )
        return Response(AdminOrderSerializer(order).data)
