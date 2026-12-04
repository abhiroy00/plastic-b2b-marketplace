from django.db.models import QuerySet

from apps.orders.models import Order
from apps.sellers.models import SellerProfile

from .models import Review


def review_for_order(order: Order) -> Review | None:
    return Review.objects.filter(order=order).first()


def reviews_for_seller(seller_profile: SellerProfile) -> QuerySet[Review]:
    """Visible (not hidden) reviews on the seller's own orders - what the
    seller, and any other signed-in party browsing the seller, may see."""
    return Review.objects.filter(order__seller_profile=seller_profile, is_hidden=False)


def reviews_for_admin() -> QuerySet[Review]:
    return Review.objects.select_related(
        "order", "order__customer_organization", "order__seller_profile__organization"
    )
