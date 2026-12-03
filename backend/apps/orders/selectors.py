from django.db.models import QuerySet

from apps.organizations.models import Organization
from apps.sellers.models import SellerProfile

from .models import Order


def orders_for_admin() -> QuerySet[Order]:
    return Order.objects.select_related(
        "customer_organization", "seller_profile__organization", "listing"
    )


def orders_for_customer(organization: Organization) -> QuerySet[Order]:
    """The customer's own orders only - never another organisation's."""
    return Order.objects.filter(customer_organization=organization).select_related(
        "seller_profile__organization", "listing"
    )


def orders_for_seller(seller_profile: SellerProfile) -> QuerySet[Order]:
    """The seller's own orders only - never another seller's."""
    return Order.objects.filter(seller_profile=seller_profile).select_related(
        "customer_organization", "listing"
    )
