from django.db.models import QuerySet

from apps.sellers.models import SellerProfile, SellerVerificationStatus

from .models import ListingStatus, SellerListing


def listings_for_catalog() -> QuerySet[SellerListing]:
    """Public-to-logged-in catalog browse (D-13): approved, active listings from an
    approved, non-suspended seller, for an active grade/category only."""
    return SellerListing.objects.filter(
        status=ListingStatus.APPROVED,
        is_active=True,
        seller_profile__status=SellerVerificationStatus.APPROVED,
        grade__is_active=True,
        grade__category__is_active=True,
    ).select_related("grade", "grade__category", "seller_profile", "seller_profile__organization")


def listings_for_seller(seller_profile: SellerProfile) -> QuerySet[SellerListing]:
    """The seller's own listings, any status - never another seller's."""
    return SellerListing.objects.filter(seller_profile=seller_profile).select_related(
        "grade", "grade__category"
    )


def listings_for_admin() -> QuerySet[SellerListing]:
    return SellerListing.objects.select_related(
        "grade", "grade__category", "seller_profile", "seller_profile__organization", "reviewed_by"
    )
