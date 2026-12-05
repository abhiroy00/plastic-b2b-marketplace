from django.core.exceptions import ValidationError
from django.db import transaction

from apps.accounts.models import Role

from .models import (
    MembershipRole,
    Organization,
    OrganizationMembership,
    OrganizationProfile,
    OrganizationType,
)

_ROLE_TO_ORG_TYPE = {
    Role.CUSTOMER: OrganizationType.CUSTOMER,
    Role.SELLER: OrganizationType.SELLER,
}


@transaction.atomic
def add_member(
    organization: Organization, user, role: str = MembershipRole.MEMBER
) -> OrganizationMembership:
    """Attach a user to an organisation, enforcing that user role and org type match.

    Admins are platform-level and never belong to a customer/seller organisation.
    """
    expected = _ROLE_TO_ORG_TYPE.get(Role(user.role))
    if expected is None or expected != organization.org_type:
        raise ValidationError("User role does not match organisation type.")
    membership, _ = OrganizationMembership.objects.get_or_create(
        user=user, organization=organization, defaults={"role": role}
    )
    return membership


@transaction.atomic
def upsert_profile(organization: Organization, data: dict) -> OrganizationProfile:
    profile, _ = OrganizationProfile.objects.update_or_create(
        organization=organization, defaults=data
    )
    return profile
