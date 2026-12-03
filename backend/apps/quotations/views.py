from django.core.exceptions import ValidationError as DjangoValidationError
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import generics
from rest_framework.exceptions import PermissionDenied
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.assignments.models import RequirementAssignment
from apps.audit.services import AuditAction, record_audit
from apps.core.permissions import IsCustomer, IsSeller, IsSuperAdmin
from apps.organizations.selectors import customer_organization_for_user
from apps.sellers.selectors import seller_organization_for_user
from apps.sellers.services import get_or_create_seller_profile

from .models import Quotation
from .selectors import quotations_for_admin, quotations_for_customer, quotations_for_seller
from .serializers import (
    AdminQuotationSerializer,
    CustomerQuotationSerializer,
    RejectQuotationSerializer,
    RevisionRequestSerializer,
    SellerQuotationSerializer,
    SubmitQuotationSerializer,
)
from .services import approve_quotation, reject_quotation, request_revision, share_quotation
from .services import submit_quotation as submit_quotation_service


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


class MyQuotationsView(generics.ListAPIView):
    """The seller's own quotations. Nothing withheld - this is their own quote."""

    permission_classes = [IsSeller]
    serializer_class = SellerQuotationSerializer
    ordering = ["-created_at"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Quotation.objects.none()
        return quotations_for_seller(_caller_seller_profile(self.request.user)).order_by(
            "-created_at"
        )


class MyQuotationDetailView(APIView):
    permission_classes = [IsSeller]

    @extend_schema(responses={200: SellerQuotationSerializer})
    def get(self, request, pk):
        quotation = get_object_or_404(
            quotations_for_seller(_caller_seller_profile(request.user)), pk=pk
        )
        return Response(SellerQuotationSerializer(quotation).data)


class SubmitQuotationView(APIView):
    """Submits (or, after a requested revision, resubmits) a quotation for the
    caller's own accepted assignment (FR-QT-01)."""

    permission_classes = [IsSeller]

    @extend_schema(request=SubmitQuotationSerializer, responses={201: SellerQuotationSerializer})
    def post(self, request, pk):
        profile = _caller_seller_profile(request.user)
        assignment = get_object_or_404(RequirementAssignment, pk=pk)
        if assignment.seller_profile_id != profile.id:
            raise PermissionDenied("You are not assigned to this requirement.")
        serializer = SubmitQuotationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            quotation = submit_quotation_service(
                assignment, data=serializer.validated_data, actor=request.user
            )
        except DjangoValidationError as exc:
            raise DRFValidationError({"detail": exc.messages}, code="invalid_state") from exc
        record_audit(
            AuditAction.QUOTATION_SUBMITTED,
            actor=request.user,
            target_type="quotation",
            target_id=str(quotation.id),
            metadata={"version": quotation.version},
            request=request,
        )
        return Response(SellerQuotationSerializer(quotation).data, status=201)


class AdminQuotationListView(generics.ListAPIView):
    permission_classes = [IsSuperAdmin]
    serializer_class = AdminQuotationSerializer
    filterset_fields = ["assignment__requirement", "status"]
    ordering_fields = ["created_at"]
    ordering = ["-created_at"]
    queryset = quotations_for_admin()


class AdminQuotationDetailView(generics.RetrieveAPIView):
    permission_classes = [IsSuperAdmin]
    serializer_class = AdminQuotationSerializer
    queryset = quotations_for_admin()


class AdminRequestRevisionView(APIView):
    permission_classes = [IsSuperAdmin]

    @extend_schema(request=RevisionRequestSerializer, responses={200: AdminQuotationSerializer})
    def post(self, request, pk):
        quotation = get_object_or_404(Quotation, pk=pk)
        serializer = RevisionRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            quotation = request_revision(
                quotation, actor=request.user, note=serializer.validated_data["note"]
            )
        except DjangoValidationError as exc:
            raise DRFValidationError({"detail": exc.messages}, code="invalid_state") from exc
        record_audit(
            AuditAction.QUOTATION_REVISION_REQUESTED,
            actor=request.user,
            target_type="quotation",
            target_id=str(quotation.id),
            request=request,
        )
        return Response(AdminQuotationSerializer(quotation).data)


class AdminShareQuotationView(APIView):
    permission_classes = [IsSuperAdmin]

    @extend_schema(request=None, responses={200: AdminQuotationSerializer})
    def post(self, request, pk):
        quotation = get_object_or_404(Quotation, pk=pk)
        try:
            quotation = share_quotation(quotation, actor=request.user)
        except DjangoValidationError as exc:
            raise DRFValidationError({"detail": exc.messages}, code="invalid_state") from exc
        record_audit(
            AuditAction.QUOTATION_SHARED,
            actor=request.user,
            target_type="quotation",
            target_id=str(quotation.id),
            request=request,
        )
        return Response(AdminQuotationSerializer(quotation).data)


class CustomerQuotationListView(generics.ListAPIView):
    """The customer's own shared-or-later quotations only (never submitted/
    revision_requested - those are internal to the seller/admin workflow)."""

    permission_classes = [IsCustomer]
    serializer_class = CustomerQuotationSerializer
    filterset_fields = ["assignment__requirement"]
    ordering = ["-created_at"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Quotation.objects.none()
        return quotations_for_customer(_caller_customer_organization(self.request.user))


def _owned_customer_quotation(user, pk) -> Quotation:
    organization = _caller_customer_organization(user)
    return get_object_or_404(quotations_for_customer(organization), pk=pk)


class CustomerQuotationDetailView(APIView):
    permission_classes = [IsCustomer]

    @extend_schema(responses={200: CustomerQuotationSerializer})
    def get(self, request, pk):
        return Response(
            CustomerQuotationSerializer(_owned_customer_quotation(request.user, pk)).data
        )


class CustomerApproveQuotationView(APIView):
    permission_classes = [IsCustomer]

    @extend_schema(request=None, responses={200: CustomerQuotationSerializer})
    def post(self, request, pk):
        quotation = _owned_customer_quotation(request.user, pk)
        try:
            quotation = approve_quotation(quotation, actor=request.user)
        except DjangoValidationError as exc:
            raise DRFValidationError({"detail": exc.messages}, code="invalid_state") from exc
        record_audit(
            AuditAction.QUOTATION_APPROVED,
            actor=request.user,
            target_type="quotation",
            target_id=str(quotation.id),
            request=request,
        )
        return Response(CustomerQuotationSerializer(quotation).data)


class CustomerRejectQuotationView(APIView):
    permission_classes = [IsCustomer]

    @extend_schema(request=RejectQuotationSerializer, responses={200: CustomerQuotationSerializer})
    def post(self, request, pk):
        quotation = _owned_customer_quotation(request.user, pk)
        serializer = RejectQuotationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            quotation = reject_quotation(
                quotation, actor=request.user, reason=serializer.validated_data["reason"]
            )
        except DjangoValidationError as exc:
            raise DRFValidationError({"detail": exc.messages}, code="invalid_state") from exc
        record_audit(
            AuditAction.QUOTATION_REJECTED,
            actor=request.user,
            target_type="quotation",
            target_id=str(quotation.id),
            request=request,
        )
        return Response(CustomerQuotationSerializer(quotation).data)
