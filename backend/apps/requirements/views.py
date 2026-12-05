from django.core.exceptions import ValidationError as DjangoValidationError
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import generics, status
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.services import AuditAction, record_audit
from apps.core.permissions import IsCustomer, IsSuperAdmin
from apps.organizations.selectors import customer_organization_for_user

from .models import Requirement
from .selectors import requirements_for_admin, requirements_for_customer
from .serializers import (
    AdminRequirementSerializer,
    RequirementCreateSerializer,
    RequirementEscalateSerializer,
    RequirementReasonActionSerializer,
    RequirementSerializer,
)
from .services import cancel_requirement, escalate_requirement, submit_requirement


def _caller_organization(user):
    organization = customer_organization_for_user(user)
    if organization is None:
        raise DRFValidationError(
            {"detail": "No customer organisation found for this account."}, code="not_found"
        )
    return organization


class MyRequirementsView(APIView):
    """The customer's own requirements (any status) and submission of a new one."""

    permission_classes = [IsCustomer]

    @extend_schema(responses={200: RequirementSerializer(many=True)})
    def get(self, request):
        organization = _caller_organization(request.user)
        requirements = requirements_for_customer(organization).order_by("-created_at")
        return Response(RequirementSerializer(requirements, many=True).data)

    @extend_schema(request=RequirementCreateSerializer, responses={201: RequirementSerializer})
    def post(self, request):
        organization = _caller_organization(request.user)
        serializer = RequirementCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        selected_seller_profile = data.pop("seller_profile", None)
        try:
            requirement = submit_requirement(
                organization,
                created_by=request.user,
                data=data,
                selected_seller_profile=selected_seller_profile,
            )
        except DjangoValidationError as exc:
            raise DRFValidationError({"detail": exc.messages}, code="invalid") from exc
        record_audit(
            AuditAction.REQUIREMENT_SUBMITTED,
            actor=request.user,
            target_type="requirement",
            target_id=str(requirement.id),
            metadata={"booking_mode": requirement.booking_mode},
            request=request,
        )
        if selected_seller_profile is not None:
            assignment = requirement.assignments.first()
            record_audit(
                AuditAction.ASSIGNMENT_CREATED,
                actor=request.user,
                target_type="requirement_assignment",
                target_id=str(assignment.id),
                metadata={"requirement_id": str(requirement.id), "booking_mode": "mode_b"},
                request=request,
            )
        return Response(RequirementSerializer(requirement).data, status=status.HTTP_201_CREATED)


def _owned_requirement(user, pk) -> Requirement:
    organization = _caller_organization(user)
    return get_object_or_404(requirements_for_customer(organization), pk=pk)


class MyRequirementDetailView(APIView):
    permission_classes = [IsCustomer]

    @extend_schema(responses={200: RequirementSerializer})
    def get(self, request, pk):
        return Response(RequirementSerializer(_owned_requirement(request.user, pk)).data)


class MyRequirementCancelView(APIView):
    permission_classes = [IsCustomer]

    @extend_schema(
        request=RequirementReasonActionSerializer, responses={200: RequirementSerializer}
    )
    def post(self, request, pk):
        requirement = _owned_requirement(request.user, pk)
        serializer = RequirementReasonActionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            requirement = cancel_requirement(
                requirement, actor=request.user, reason=serializer.validated_data["reason"]
            )
        except DjangoValidationError as exc:
            raise DRFValidationError({"detail": exc.messages}, code="invalid_state") from exc
        record_audit(
            AuditAction.REQUIREMENT_CANCELLED,
            actor=request.user,
            target_type="requirement",
            target_id=str(requirement.id),
            request=request,
        )
        return Response(RequirementSerializer(requirement).data)


class AdminRequirementListView(generics.ListAPIView):
    permission_classes = [IsSuperAdmin]
    serializer_class = AdminRequirementSerializer
    filterset_fields = ["status", "is_escalated", "category"]
    ordering_fields = ["created_at"]
    ordering = ["-created_at"]
    queryset = requirements_for_admin()


class AdminRequirementDetailView(generics.RetrieveAPIView):
    permission_classes = [IsSuperAdmin]
    serializer_class = AdminRequirementSerializer
    queryset = requirements_for_admin()


class AdminRequirementCancelView(APIView):
    permission_classes = [IsSuperAdmin]

    @extend_schema(
        request=RequirementReasonActionSerializer, responses={200: AdminRequirementSerializer}
    )
    def post(self, request, pk):
        requirement = get_object_or_404(Requirement, pk=pk)
        serializer = RequirementReasonActionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            requirement = cancel_requirement(
                requirement, actor=request.user, reason=serializer.validated_data["reason"]
            )
        except DjangoValidationError as exc:
            raise DRFValidationError({"detail": exc.messages}, code="invalid_state") from exc
        record_audit(
            AuditAction.REQUIREMENT_CANCELLED,
            actor=request.user,
            target_type="requirement",
            target_id=str(requirement.id),
            request=request,
        )
        return Response(AdminRequirementSerializer(requirement).data)


class AdminRequirementEscalateView(APIView):
    permission_classes = [IsSuperAdmin]

    @extend_schema(
        request=RequirementEscalateSerializer, responses={200: AdminRequirementSerializer}
    )
    def post(self, request, pk):
        requirement = get_object_or_404(Requirement, pk=pk)
        serializer = RequirementEscalateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        requirement = escalate_requirement(requirement, note=serializer.validated_data["note"])
        record_audit(
            AuditAction.REQUIREMENT_ESCALATED,
            actor=request.user,
            target_type="requirement",
            target_id=str(requirement.id),
            request=request,
        )
        return Response(AdminRequirementSerializer(requirement).data)
