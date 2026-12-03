from django.db.models import QuerySet

from apps.organizations.models import Organization, OrganizationType
from apps.organizations.selectors import organizations_for_user

from .models import SellerProfile


def seller_organization_for_user(user) -> Organization | None:
    """The single seller organisation the caller belongs to, or None.

    Registration creates exactly one organisation per account (Phase 2), so a
    seller user has at most one. Super Admins have no "own" organisation.
    """
    return (
        organizations_for_user(user).filter(org_type=OrganizationType.SELLER).order_by("id").first()
    )


def seller_profiles_for_admin() -> QuerySet[SellerProfile]:
    """All seller profiles, for Super Admin review. Never used for a seller's own view."""
    return SellerProfile.objects.select_related("organization", "reviewed_by")
