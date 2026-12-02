from django.db.models import Prefetch
from rest_framework import viewsets

from .models import Organization, OrganizationMembership
from .selectors import organizations_for_user
from .serializers import OrganizationSerializer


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
