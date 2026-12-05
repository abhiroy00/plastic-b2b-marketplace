from django.core.exceptions import ValidationError as DjangoValidationError
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import generics, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.services import AuditAction, record_audit
from apps.core.permissions import IsSeller, IsSuperAdmin
from apps.requirements.models import Requirement
from apps.sellers.models import SellerProfile
from apps.sellers.selectors import seller_organization_for_user
from apps.sellers.services import get_or_create_seller_profile

from .models import RequirementAssignment
from .selectors import (
    assignments_for_admin,
    assignments_for_seller,
    eligible_sellers_for_requirement,
)
from .serializers import (
    AdminAssignmentSerializer,
    AssignmentReasonActionSerializer,
    AssignSellersSerializer,
    EligibleSellerSerializer,
    SellerAssignmentSerializer,
)
from .services import accept_assignment, assign_sellers, reject_assignment


def _caller_seller_profile(user):
    organization = seller_organization_for_user(user)
    if organization is None:
        raise DRFValidationError(
            {"detail": "No seller organisation found for this account."}, code="not_found"
        )
    return get_or_create_seller_profile(organization)


class AdminEligibleSellersView(APIView):
    """Approved sellers whose active listings match the requirement's category/grade."""

    permission_classes = [IsSuperAdmin]

    @extend_schema(responses={200: EligibleSellerSerializer(many=True)})
    def get(self, request, pk):
        requirement = get_object_or_404(Requirement, pk=pk)
        sellers = eligible_sellers_for_requirement(requirement)
        return Response(EligibleSellerSerializer(sellers, many=True).data)


class AdminAssignSellersView(APIView):
    """Assigns 1..n eligible sellers to a requirement (FR-RFQ-02)."""

    permission_classes = [IsSuperAdmin]

    @extend_schema(
        request=AssignSellersSerializer, responses={201: AdminAssignmentSerializer(many=True)}
    )
    def post(self, request, pk):
        requirement = get_object_or_404(Requirement, pk=pk)
        serializer = AssignSellersSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        seller_profiles = [
            get_object_or_404(SellerProfile, pk=spid)
            for spid in serializer.validated_data["seller_profile_ids"]
        ]
        try:
            assignments = assign_sellers(requirement, seller_profiles, actor=request.user)
        except DjangoValidationError as exc:
            raise DRFValidationError({"detail": exc.messages}, code="invalid_state") from exc
        for assignment in assignments:
            record_audit(
                AuditAction.ASSIGNMENT_CREATED,
                actor=request.user,
                target_type="requirement_assignment",
                target_id=str(assignment.id),
                metadata={"requirement_id": str(requirement.id)},
                request=request,
            )
        return Response(
            AdminAssignmentSerializer(assignments, many=True).data, status=status.HTTP_201_CREATED
        )


class AdminAssignmentListView(generics.ListAPIView):
    permission_classes = [IsSuperAdmin]
    serializer_class = AdminAssignmentSerializer
    filterset_fields = ["requirement", "status"]
    ordering_fields = ["created_at"]
    ordering = ["-created_at"]
    queryset = assignments_for_admin()


class MyAssignmentsView(generics.ListAPIView):
    """The seller's own assignments. Requirement fields are the D-05-safe subset only."""

    permission_classes = [IsSeller]
    serializer_class = SellerAssignmentSerializer
    ordering = ["-created_at"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return RequirementAssignment.objects.none()
        return assignments_for_seller(_caller_seller_profile(self.request.user)).order_by(
            "-created_at"
        )


def _owned_assignment(user, pk) -> RequirementAssignment:
    profile = _caller_seller_profile(user)
    assignment = get_object_or_404(RequirementAssignment, pk=pk)
    if assignment.seller_profile_id != profile.id:
        raise PermissionDenied("You are not assigned to this requirement.")
    return assignment


class MyAssignmentAcceptView(APIView):
    permission_classes = [IsSeller]

    @extend_schema(request=None, responses={200: SellerAssignmentSerializer})
    def post(self, request, pk):
        assignment = _owned_assignment(request.user, pk)
        try:
            assignment = accept_assignment(assignment, actor=request.user)
        except DjangoValidationError as exc:
            raise DRFValidationError({"detail": exc.messages}, code="invalid_state") from exc
        record_audit(
            AuditAction.ASSIGNMENT_ACCEPTED,
            actor=request.user,
            target_type="requirement_assignment",
            target_id=str(assignment.id),
            request=request,
        )
        return Response(SellerAssignmentSerializer(assignment).data)


class MyAssignmentRejectView(APIView):
    permission_classes = [IsSeller]

    @extend_schema(
        request=AssignmentReasonActionSerializer, responses={200: SellerAssignmentSerializer}
    )
    def post(self, request, pk):
        assignment = _owned_assignment(request.user, pk)
        serializer = AssignmentReasonActionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            assignment = reject_assignment(
                assignment, actor=request.user, reason=serializer.validated_data["reason"]
            )
        except DjangoValidationError as exc:
            raise DRFValidationError({"detail": exc.messages}, code="invalid_state") from exc
        record_audit(
            AuditAction.ASSIGNMENT_REJECTED,
            actor=request.user,
            target_type="requirement_assignment",
            target_id=str(assignment.id),
            request=request,
        )
        return Response(SellerAssignmentSerializer(assignment).data)
