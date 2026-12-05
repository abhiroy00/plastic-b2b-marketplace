from django.core.exceptions import ValidationError as DjangoValidationError
from django.http import FileResponse
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import generics
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.services import AuditAction, record_audit
from apps.core.permissions import IsCustomer, IsSuperAdmin
from apps.orders.models import Order
from apps.orders.selectors import orders_for_customer
from apps.organizations.selectors import customer_organization_for_user

from .models import SellerPayout
from .selectors import (
    commission_percent,
    gst_percent,
    invoice_for_order,
    payments_for_admin,
    payouts_for_admin,
    set_commission_percent,
    set_gst_percent,
)
from .serializers import (
    AdminPaymentSerializer,
    ConfirmPaymentSerializer,
    FailPaymentSerializer,
    MarkPayoutPaidSerializer,
    PaymentSerializer,
    PlatformSettingsSerializer,
    SellerPayoutSerializer,
)
from .services import confirm_payment, create_payment_order, fail_payment, mark_payout_paid


def _caller_customer_organization(user):
    organization = customer_organization_for_user(user)
    if organization is None:
        raise DRFValidationError(
            {"detail": "No customer organisation found for this account."}, code="not_found"
        )
    return organization


def _owned_customer_order(user, pk) -> Order:
    return get_object_or_404(orders_for_customer(_caller_customer_organization(user)), pk=pk)


class CreatePaymentOrderView(APIView):
    """Starts (or returns the existing) Razorpay order for the caller's own
    order (D-03). With Razorpay disabled in this environment, a clearly
    labelled dev stub id is used instead."""

    permission_classes = [IsCustomer]

    @extend_schema(request=None, responses={201: PaymentSerializer})
    def post(self, request, pk):
        order = _owned_customer_order(request.user, pk)
        try:
            payment = create_payment_order(order, actor=request.user)
        except DjangoValidationError as exc:
            raise DRFValidationError({"detail": exc.messages}, code="invalid_state") from exc
        record_audit(
            AuditAction.PAYMENT_ORDER_CREATED,
            actor=request.user,
            target_type="order",
            target_id=str(order.id),
            request=request,
        )
        return Response(PaymentSerializer(payment).data, status=201)


class ConfirmPaymentView(APIView):
    """Confirms the caller's own payment (D-03/D-09): transitions the order
    to processing, generates the invoice (D-01/D-02), and queues the
    seller's payout (D-04)."""

    permission_classes = [IsCustomer]

    @extend_schema(request=ConfirmPaymentSerializer, responses={200: PaymentSerializer})
    def post(self, request, pk):
        order = _owned_customer_order(request.user, pk)
        serializer = ConfirmPaymentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            payment = confirm_payment(
                order,
                razorpay_payment_id=serializer.validated_data["razorpay_payment_id"],
                razorpay_signature=serializer.validated_data.get("razorpay_signature", ""),
                actor=request.user,
            )
        except DjangoValidationError as exc:
            raise DRFValidationError({"detail": exc.messages}, code="invalid_state") from exc
        record_audit(
            AuditAction.PAYMENT_CONFIRMED,
            actor=request.user,
            target_type="order",
            target_id=str(order.id),
            request=request,
        )
        return Response(PaymentSerializer(payment).data)


class CustomerInvoiceDownloadView(APIView):
    """Streams the caller's own order's invoice PDF."""

    permission_classes = [IsCustomer]

    @extend_schema(responses={200: None})
    def get(self, request, pk):
        order = _owned_customer_order(request.user, pk)
        invoice = invoice_for_order(order)
        if invoice is None:
            raise DRFValidationError(
                {"detail": "No invoice has been generated for this order yet."}, code="not_found"
            )
        return FileResponse(
            invoice.pdf_file.open("rb"), as_attachment=True, filename=f"{invoice.public_id}.pdf"
        )


class AdminPaymentListView(generics.ListAPIView):
    permission_classes = [IsSuperAdmin]
    serializer_class = AdminPaymentSerializer
    filterset_fields = ["status"]
    ordering_fields = ["created_at"]
    ordering = ["-created_at"]
    queryset = payments_for_admin()


class AdminInvoiceDownloadView(APIView):
    permission_classes = [IsSuperAdmin]

    @extend_schema(responses={200: None})
    def get(self, request, pk):
        order = get_object_or_404(Order, pk=pk)
        invoice = invoice_for_order(order)
        if invoice is None:
            raise DRFValidationError(
                {"detail": "No invoice has been generated for this order yet."}, code="not_found"
            )
        return FileResponse(
            invoice.pdf_file.open("rb"), as_attachment=True, filename=f"{invoice.public_id}.pdf"
        )


class AdminFailPaymentView(APIView):
    permission_classes = [IsSuperAdmin]

    @extend_schema(request=FailPaymentSerializer, responses={200: AdminPaymentSerializer})
    def post(self, request, pk):
        order = get_object_or_404(Order, pk=pk)
        serializer = FailPaymentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            payment = fail_payment(
                order, reason=serializer.validated_data["reason"], actor=request.user
            )
        except DjangoValidationError as exc:
            raise DRFValidationError({"detail": exc.messages}, code="invalid_state") from exc
        record_audit(
            AuditAction.PAYMENT_FAILED,
            actor=request.user,
            target_type="order",
            target_id=str(order.id),
            request=request,
        )
        return Response(AdminPaymentSerializer(payment).data)


class AdminPayoutListView(generics.ListAPIView):
    permission_classes = [IsSuperAdmin]
    serializer_class = SellerPayoutSerializer
    filterset_fields = ["status"]
    ordering_fields = ["created_at"]
    ordering = ["-created_at"]
    queryset = payouts_for_admin()


class AdminMarkPayoutPaidView(APIView):
    permission_classes = [IsSuperAdmin]

    @extend_schema(request=MarkPayoutPaidSerializer, responses={200: SellerPayoutSerializer})
    def post(self, request, pk):
        payout = get_object_or_404(SellerPayout, pk=pk)
        serializer = MarkPayoutPaidSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            payout = mark_payout_paid(
                payout, actor=request.user, note=serializer.validated_data.get("note", "")
            )
        except DjangoValidationError as exc:
            raise DRFValidationError({"detail": exc.messages}, code="invalid_state") from exc
        record_audit(
            AuditAction.PAYOUT_MARKED_PAID,
            actor=request.user,
            target_type="payout",
            target_id=str(payout.id),
            request=request,
        )
        return Response(SellerPayoutSerializer(payout).data)


class AdminPlatformSettingsView(APIView):
    """D-02/D-04: the flat GST and commission percentages, Super Admin-editable."""

    permission_classes = [IsSuperAdmin]

    @extend_schema(responses={200: PlatformSettingsSerializer})
    def get(self, request):
        return Response(
            PlatformSettingsSerializer(
                {"gst_percent": gst_percent(), "commission_percent": commission_percent()}
            ).data
        )

    @extend_schema(request=PlatformSettingsSerializer, responses={200: PlatformSettingsSerializer})
    def put(self, request):
        serializer = PlatformSettingsSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        set_gst_percent(serializer.validated_data["gst_percent"])
        set_commission_percent(serializer.validated_data["commission_percent"])
        record_audit(
            AuditAction.PLATFORM_SETTINGS_UPDATED,
            actor=request.user,
            target_type="platform_settings",
            metadata={
                "gst_percent": str(serializer.validated_data["gst_percent"]),
                "commission_percent": str(serializer.validated_data["commission_percent"]),
            },
            request=request,
        )
        return Response(serializer.data)
