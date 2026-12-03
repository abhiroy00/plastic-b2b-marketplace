from django.db.models import Prefetch
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response

from apps.accounts.models import Role
from apps.audit.services import AuditAction, record_audit

from .models import MembershipRole, Organization, OrganizationMembership, OrganizationProfile
from .selectors import organizations_for_user
from .serializers import OrganizationProfileSerializer, OrganizationSerializer
from .services import upsert_profile


class OrganizationViewSet(viewsets.ReadOnlyModelViewSet):
    """Organisations visible to the caller. Non-members get 404, never 403, so the
    existence of other tenants' records is not disclosed."""

    serializer_class = OrganizationSerializer
    filterset_fields = ["org_type", "is_active"]
    ordering_fields = ["name", "created_at"]
    ordering = ["name"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Organization.objects.none()
        user = self.request.user
        return organizations_for_user(user).prefetch_related(
            Prefetch(
                "memberships",
                queryset=OrganizationMembership.objects.filter(user=user),
                to_attr="mine",
            )
        )

    @action(detail=True, methods=["get", "put"], url_path="profile")
    def profile(self, request, pk=None):
        """Business profile (GST, addresses, billing). Members see it; only the
        owner or Super Admin may edit it. Non-members never reach here: the
        queryset above already turns a foreign tenant into a 404."""
        organization = self.get_object()
        if request.method == "GET":
            try:
                instance = organization.profile
            except OrganizationProfile.DoesNotExist:
                instance = OrganizationProfile(organization=organization)
            return Response(OrganizationProfileSerializer(instance).data)

        user = request.user
        membership = next(iter(getattr(organization, "mine", [])), None)
        is_owner = membership is not None and membership.role == MembershipRole.OWNER
        if user.role != Role.SUPER_ADMIN and not is_owner:
            raise PermissionDenied("Only the organisation owner can edit the business profile.")
        serializer = OrganizationProfileSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        upsert_profile(organization, serializer.validated_data)
        record_audit(
            AuditAction.ORGANIZATION_PROFILE_UPDATED,
            actor=user,
            target_type="organization",
            target_id=str(organization.id),
            request=request,
        )
        return Response(OrganizationProfileSerializer(organization.profile).data)
