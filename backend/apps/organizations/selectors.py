from django.db.models import QuerySet

from apps.accounts.models import Role

from .models import MembershipRole, Organization, OrganizationType


def organizations_for_user(user) -> QuerySet[Organization]:
    """Organisation-level data isolation: users only ever see organisations they belong to.

    Super Admins have platform-wide visibility. Every future org-owned queryset must be
    derived from a selector like this one, never from ``Model.objects.all()``.
    """
    if not user.is_authenticated or not user.is_active:
        return Organization.objects.none()
    if user.role == Role.SUPER_ADMIN:
        return Organization.objects.all()
    return Organization.objects.filter(memberships__user=user).distinct()


def customer_organization_for_user(user) -> Organization | None:
    """The single customer organisation the caller belongs to, or None.

    Registration creates exactly one organisation per account (Phase 2), so a
    customer user has at most one. Super Admins have no "own" organisation.
    """
    return (
        organizations_for_user(user)
        .filter(org_type=OrganizationType.CUSTOMER)
        .order_by("id")
        .first()
    )


def owner_public_id(organization: Organization) -> str:
    """The organisation's owner's public ID (``CUxxxxx``/``SLxxxx``) - the only
    identity exposed to the other party in a transaction (D-05/D-06).
    Registration creates exactly one member per organisation (Phase 2), so
    "owner" is unambiguous."""
    membership = (
        organization.memberships.filter(role=MembershipRole.OWNER).select_related("user").first()
    )
    return membership.user.public_id if membership else ""
