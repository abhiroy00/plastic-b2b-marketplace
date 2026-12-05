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


class OrganizationProfile(TimeStampedModel):
    """Business profile: GST, addresses, billing/contact details.

    Separate, access-controlled table (never joined into the public Organization
    serializer): visible only to org members and Super Admin. Bank details and KYC
    documents are out of scope here and arrive with seller verification (Phase 3).
    """

    organization = models.OneToOneField(
        Organization, on_delete=models.CASCADE, related_name="profile"
    )
    gst_number = models.CharField(max_length=15, blank=True)
    pan_number = models.CharField(max_length=10, blank=True)
    contact_phone = models.CharField(max_length=20, blank=True)
    contact_email = models.EmailField(max_length=254, blank=True)
    registered_address_line1 = models.CharField(max_length=200, blank=True)
    registered_address_line2 = models.CharField(max_length=200, blank=True)
    registered_city = models.CharField(max_length=100, blank=True)
    registered_state = models.CharField(max_length=100, blank=True)
    registered_postal_code = models.CharField(max_length=12, blank=True)
    registered_country = models.CharField(max_length=100, default="India")
    billing_same_as_registered = models.BooleanField(default=True)
    billing_address_line1 = models.CharField(max_length=200, blank=True)
    billing_address_line2 = models.CharField(max_length=200, blank=True)
    billing_city = models.CharField(max_length=100, blank=True)
    billing_state = models.CharField(max_length=100, blank=True)
    billing_postal_code = models.CharField(max_length=12, blank=True)
    billing_country = models.CharField(max_length=100, default="India")

    def __str__(self) -> str:
        return f"Profile for {self.organization_id}"
