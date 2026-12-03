from django.db.models import QuerySet

from apps.inventory.models import ListingStatus
from apps.requirements.models import Requirement
from apps.sellers.models import SellerProfile, SellerVerificationStatus

from .models import RequirementAssignment


def assignments_for_admin() -> QuerySet[RequirementAssignment]:
    return RequirementAssignment.objects.select_related(
        "requirement", "seller_profile__organization", "assigned_by"
    )


def assignments_for_seller(seller_profile: SellerProfile) -> QuerySet[RequirementAssignment]:
    """The seller's own assignments only - never another seller's."""
    return RequirementAssignment.objects.filter(seller_profile=seller_profile).select_related(
        "requirement", "requirement__category", "requirement__grade"
    )


def _sellers_matching_requirement(requirement: Requirement) -> QuerySet[SellerProfile]:
    """Approved sellers with an approved, active listing matching the requirement's
    category (and grade, if specified) - the base eligibility rule, shared by the
    admin's eligible-sellers suggestion and by assignment validation (Mode A and B
    alike, per CLAUDE.md: same services, no duplicated logic)."""
    qs = SellerProfile.objects.filter(
        status=SellerVerificationStatus.APPROVED,
        listings__status=ListingStatus.APPROVED,
        listings__is_active=True,
        listings__grade__category=requirement.category,
    )
    if requirement.grade_id:
        qs = qs.filter(listings__grade=requirement.grade)
    return qs


def eligible_sellers_for_requirement(requirement: Requirement) -> QuerySet[SellerProfile]:
    """Matching sellers not yet assigned to this requirement - for the admin's
    assignment picker (Mode A)."""
    return (
        _sellers_matching_requirement(requirement)
        .exclude(assignments__requirement=requirement)
        .select_related("organization")
        .distinct()
    )


def seller_matches_requirement(requirement: Requirement, seller_profile: SellerProfile) -> bool:
    """Whether ``seller_profile`` has an approved, active listing matching this
    requirement - used to validate a single seller before assigning them,
    whether chosen by the admin (Mode A) or directly by the customer (Mode B)."""
    return _sellers_matching_requirement(requirement).filter(pk=seller_profile.pk).exists()
