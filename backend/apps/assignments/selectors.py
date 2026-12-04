from decimal import Decimal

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


def eligible_sellers_for_requirement(requirement: Requirement) -> list[SellerProfile]:
    """Matching sellers not yet assigned to this requirement - for the admin's
    assignment picker (Mode A). Phase 13 (suggestion only, approved as a
    surfacing of this existing selector with a stock-sufficiency signal, never
    an auto-assignment): each seller gets ``available_kg`` (their total
    available stock across listings matching this requirement's category/
    grade) and ``meets_quantity`` (whether that stock covers the requirement),
    computed in Python rather than via a DB aggregate - the matching-listings
    filter above already fans a seller out across multiple joined rows, so an
    ORM ``Sum`` here would double-count; the eligible-seller list is always
    small enough (approved sellers with a matching listing) for this to cost
    nothing. Sorted sufficient-stock-first, then by available stock
    descending - the admin still chooses and assigns manually, nothing here
    assigns anyone."""
    sellers = list(
        _sellers_matching_requirement(requirement)
        .exclude(assignments__requirement=requirement)
        .select_related("organization")
        .prefetch_related("listings__grade", "listings__inventory")
        .distinct()
    )

    def _matches(listing) -> bool:
        return (
            listing.status == ListingStatus.APPROVED
            and listing.is_active
            and listing.grade.category_id == requirement.category_id
            and (not requirement.grade_id or listing.grade_id == requirement.grade_id)
        )

    def _stock(listing) -> Decimal:
        if not hasattr(listing, "inventory"):
            return Decimal("0")
        return listing.inventory.quantity_available_kg

    for seller in sellers:
        seller.available_kg = sum(
            (_stock(listing) for listing in seller.listings.all() if _matches(listing)),
            Decimal("0"),
        )
        seller.meets_quantity = seller.available_kg >= requirement.quantity_kg
    sellers.sort(key=lambda s: (not s.meets_quantity, -s.available_kg))
    return sellers


def seller_matches_requirement(requirement: Requirement, seller_profile: SellerProfile) -> bool:
    """Whether ``seller_profile`` has an approved, active listing matching this
    requirement - used to validate a single seller before assigning them,
    whether chosen by the admin (Mode A) or directly by the customer (Mode B)."""
    return _sellers_matching_requirement(requirement).filter(pk=seller_profile.pk).exists()
