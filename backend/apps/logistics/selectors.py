from django.db.models import QuerySet

from .models import Shipment


def shipments_for_order(order) -> QuerySet[Shipment]:
    return Shipment.objects.filter(order=order).prefetch_related("delivery_records")


def latest_shipment_for_order(order) -> Shipment | None:
    return Shipment.objects.filter(order=order).order_by("-created_at").first()


def shipments_for_admin() -> QuerySet[Shipment]:
    return Shipment.objects.select_related(
        "order__customer_organization", "order__seller_profile__organization"
    )
