from django.core.exceptions import ValidationError as DjangoValidationError
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import generics
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.services import AuditAction, record_audit
from apps.core.permissions import IsCustomer, IsSeller, IsSuperAdmin
from apps.orders.models import Order
from apps.orders.selectors import orders_for_customer, orders_for_seller
from apps.organizations.selectors import customer_organization_for_user
from apps.sellers.selectors import seller_organization_for_user
from apps.sellers.services import get_or_create_seller_profile

from .models import Complaint
from .selectors import complaints_for_admin, complaints_for_customer, complaints_for_seller
from .serializers import (
    AdminComplaintSerializer,
    ComplaintSerializer,
    RaiseComplaintSerializer,
    ResolveComplaintSerializer,
)
from .services import (
    mark_in_review,
    raise_customer_complaint,
    raise_seller_complaint,
    reject_complaint,
    resolve_complaint,
)


def _caller_customer_organization(user):
    organization = customer_organization_for_user(user)
    if organization is None:
        raise DRFValidationError(
            {"detail": "No customer organisation found for this account."}, code="not_found"
        )
    return organization


def _caller_seller_profile(user):
    organization = seller_organization_for_user(user)
    if organization is None:
        raise DRFValidationError(
            {"detail": "No seller organisation found for this account."}, code="not_found"
        )
    return get_or_create_seller_profile(organization)


def _owned_customer_order(user, pk) -> Order:
    return get_object_or_404(orders_for_customer(_caller_customer_organization(user)), pk=pk)


def _owned_seller_order(user, pk) -> Order:
    return get_object_or_404(orders_for_seller(_caller_seller_profile(user)), pk=pk)


class CustomerComplaintListView(generics.ListAPIView):
    permission_classes = [IsCustomer]
    serializer_class = ComplaintSerializer
    ordering = ["-created_at"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Complaint.objects.none()
        return complaints_for_customer(_caller_customer_organization(self.request.user))


class CustomerRaiseComplaintView(APIView):
    permission_classes = [IsCustomer]

    @extend_schema(request=RaiseComplaintSerializer, responses={201: ComplaintSerializer})
    def post(self, request, pk):
        order = _owned_customer_order(request.user, pk)
        serializer = RaiseComplaintSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            complaint = raise_customer_complaint(
                order, actor=request.user, description=serializer.validated_data["description"]
            )
        except DjangoValidationError as exc:
            raise DRFValidationError({"detail": exc.messages}, code="invalid_state") from exc
        return Response(ComplaintSerializer(complaint).data, status=201)


class SellerComplaintListView(generics.ListAPIView):
    permission_classes = [IsSeller]
    serializer_class = ComplaintSerializer
    ordering = ["-created_at"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Complaint.objects.none()
        return complaints_for_seller(_caller_seller_profile(self.request.user))


class SellerRaiseComplaintView(APIView):
    permission_classes = [IsSeller]

    @extend_schema(request=RaiseComplaintSerializer, responses={201: ComplaintSerializer})
    def post(self, request, pk):
        order = _owned_seller_order(request.user, pk)
        serializer = RaiseComplaintSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            complaint = raise_seller_complaint(
                order, actor=request.user, description=serializer.validated_data["description"]
            )
        except DjangoValidationError as exc:
            raise DRFValidationError({"detail": exc.messages}, code="invalid_state") from exc
        return Response(ComplaintSerializer(complaint).data, status=201)


class AdminComplaintListView(generics.ListAPIView):
    permission_classes = [IsSuperAdmin]
    serializer_class = AdminComplaintSerializer
    filterset_fields = ["status"]
    ordering_fields = ["created_at"]
    ordering = ["-created_at"]
    queryset = complaints_for_admin()


class AdminMarkInReviewView(APIView):
    permission_classes = [IsSuperAdmin]

    @extend_schema(request=None, responses={200: AdminComplaintSerializer})
    def post(self, request, pk):
        complaint = get_object_or_404(complaints_for_admin(), pk=pk)
        try:
            complaint = mark_in_review(complaint, actor=request.user)
        except DjangoValidationError as exc:
            raise DRFValidationError({"detail": exc.messages}, code="invalid_state") from exc
        record_audit(
            AuditAction.COMPLAINT_MARKED_IN_REVIEW,
            actor=request.user,
            target_type="complaint",
            target_id=str(complaint.id),
            request=request,
        )
        return Response(AdminComplaintSerializer(complaint).data)


class AdminResolveComplaintView(APIView):
    permission_classes = [IsSuperAdmin]

    @extend_schema(request=ResolveComplaintSerializer, responses={200: AdminComplaintSerializer})
    def post(self, request, pk):
        complaint = get_object_or_404(complaints_for_admin(), pk=pk)
        serializer = ResolveComplaintSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            complaint = resolve_complaint(
                complaint,
                actor=request.user,
                resolution_note=serializer.validated_data["resolution_note"],
            )
        except DjangoValidationError as exc:
            raise DRFValidationError({"detail": exc.messages}, code="invalid_state") from exc
        record_audit(
            AuditAction.COMPLAINT_RESOLVED,
            actor=request.user,
            target_type="complaint",
            target_id=str(complaint.id),
            request=request,
        )
        return Response(AdminComplaintSerializer(complaint).data)


class AdminRejectComplaintView(APIView):
    permission_classes = [IsSuperAdmin]

    @extend_schema(request=ResolveComplaintSerializer, responses={200: AdminComplaintSerializer})
    def post(self, request, pk):
        complaint = get_object_or_404(complaints_for_admin(), pk=pk)
        serializer = ResolveComplaintSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            complaint = reject_complaint(
                complaint,
                actor=request.user,
                resolution_note=serializer.validated_data["resolution_note"],
            )
        except DjangoValidationError as exc:
            raise DRFValidationError({"detail": exc.messages}, code="invalid_state") from exc
        record_audit(
            AuditAction.COMPLAINT_REJECTED,
            actor=request.user,
            target_type="complaint",
            target_id=str(complaint.id),
            request=request,
        )
        return Response(AdminComplaintSerializer(complaint).data)
