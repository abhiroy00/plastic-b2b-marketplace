from django.db.models import QuerySet

from apps.organizations.models import Organization
from apps.sellers.models import SellerProfile

from .models import Complaint


def complaints_for_customer(organization: Organization) -> QuerySet[Complaint]:
    """Every complaint on the customer's own orders - whichever side raised it,
    since a complaint about your own order is yours to track regardless of
    who filed it."""
    return Complaint.objects.filter(order__customer_organization=organization).select_related(
        "order"
    )


def complaints_for_seller(seller_profile: SellerProfile) -> QuerySet[Complaint]:
    return Complaint.objects.filter(order__seller_profile=seller_profile).select_related("order")


def complaints_for_admin() -> QuerySet[Complaint]:
    return Complaint.objects.select_related(
        "order", "order__customer_organization", "order__seller_profile__organization"
    )
