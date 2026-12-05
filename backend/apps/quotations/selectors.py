from django.db.models import QuerySet

from apps.organizations.models import Organization
from apps.sellers.models import SellerProfile

from .models import Quotation, QuotationStatus

CUSTOMER_VISIBLE_STATUSES = {
    QuotationStatus.SHARED,
    QuotationStatus.APPROVED,
    QuotationStatus.REJECTED,
    QuotationStatus.EXPIRED,
}


def quotations_for_seller(seller_profile: SellerProfile) -> QuerySet[Quotation]:
    """The seller's own quotations only - never another seller's."""
    return Quotation.objects.filter(assignment__seller_profile=seller_profile).select_related(
        "assignment", "assignment__requirement"
    )


def quotations_for_admin() -> QuerySet[Quotation]:
    return Quotation.objects.select_related(
        "assignment",
        "assignment__requirement",
        "assignment__requirement__customer_organization",
        "assignment__seller_profile__organization",
    )


def quotations_for_customer(organization: Organization) -> QuerySet[Quotation]:
    """A customer's own requirements' quotations, but only once shared or later
    (SUBMITTED/REVISION_REQUESTED are internal to the seller/admin workflow -
    never shown to the customer). The seller is identified elsewhere (in the
    serializer) by public ID only (D-06)."""
    return Quotation.objects.filter(
        assignment__requirement__customer_organization=organization,
        status__in=CUSTOMER_VISIBLE_STATUSES,
    ).select_related("assignment", "assignment__requirement", "assignment__seller_profile")
