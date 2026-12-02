from django.conf import settings
from django.db import models

from apps.core.models import TimeStampedModel


class OrganizationType(models.TextChoices):
    CUSTOMER = "customer", "Customer organisation"
    SELLER = "seller", "Seller organisation"


class MembershipRole(models.TextChoices):
    OWNER = "owner", "Owner"
    MEMBER = "member", "Member"


class Organization(TimeStampedModel):
    """Tenant boundary. Business/KYC/GST details are added in Phases 2-3."""

    name = models.CharField(max_length=200)
    org_type = models.CharField(max_length=20, choices=OrganizationType.choices)
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(org_type__in=OrganizationType.values), name="org_type_valid"
            )
        ]
        indexes = [models.Index(fields=["org_type", "is_active"], name="org_type_active_idx")]

    def __str__(self) -> str:
        return self.name


class OrganizationMembership(TimeStampedModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="memberships"
    )
    organization = models.ForeignKey(
        Organization, on_delete=models.CASCADE, related_name="memberships"
    )
    role = models.CharField(
        max_length=20, choices=MembershipRole.choices, default=MembershipRole.MEMBER
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user", "organization"], name="membership_user_org_unique"
            ),
            models.CheckConstraint(
                condition=models.Q(role__in=MembershipRole.values), name="membership_role_valid"
            ),
        ]
        indexes = [models.Index(fields=["organization", "role"], name="membership_org_role_idx")]
