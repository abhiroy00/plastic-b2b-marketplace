from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.orders.models import Order

from .models import DeliveryRecord, Shipment, ShipmentStatus
from .selectors import latest_shipment_for_order


@transaction.atomic
def dispatch_order(
    order: Order, *, carrier_name: str = "", tracking_reference: str = "", actor
) -> Shipment:
    """Creates the order's (first, or redispatched) ``Shipment`` and moves the
    order to ``dispatched``. Idempotency guard is the order's own status (same
    pattern as the other Phase 8/9 transitions) - a repeated call while the
    order is already past ``processing`` is rejected rather than silently
    creating a second shipment."""
    from apps.orders.services import mark_dispatched

    order = mark_dispatched(order, actor=actor)
    shipment = Shipment.objects.create(
        order=order,
        status=ShipmentStatus.DISPATCHED,
        carrier_name=carrier_name,
        tracking_reference=tracking_reference,
    )
    DeliveryRecord.objects.create(shipment=shipment, status=ShipmentStatus.DISPATCHED, actor=actor)

    from apps.notifications.models import NotificationType
    from apps.notifications.services import notify
    from apps.organizations.selectors import organization_owner

    notify(
        organization_owner(order.customer_organization),
        notif_type=NotificationType.ORDER_DISPATCHED,
        title="Order dispatched",
        body=f"Order {order.public_id} has been dispatched.",
    )
    return shipment


def _active_shipment(order: Order) -> Shipment:
    shipment = latest_shipment_for_order(order)
    if shipment is None:
        raise ValidationError("This order has not been dispatched yet.", code="not_found")
    return shipment


@transaction.atomic
def mark_shipment_in_transit(order: Order, *, actor, note: str = "") -> Shipment:
    from apps.orders.services import mark_in_transit

    shipment = _active_shipment(order)
    if shipment.status != ShipmentStatus.DISPATCHED:
        raise ValidationError(
            f"Cannot mark in transit while shipment status is '{shipment.status}'.",
            code="invalid_state",
        )
    mark_in_transit(order, actor=actor)
    shipment.status = ShipmentStatus.IN_TRANSIT
    shipment.save(update_fields=["status", "updated_at"])
    DeliveryRecord.objects.create(
        shipment=shipment, status=ShipmentStatus.IN_TRANSIT, note=note, actor=actor
    )
    return shipment


@transaction.atomic
def mark_shipment_delivered(order: Order, *, actor, note: str = "") -> Shipment:
    from apps.orders.services import mark_delivered

    shipment = _active_shipment(order)
    if shipment.status != ShipmentStatus.IN_TRANSIT:
        raise ValidationError(
            f"Cannot mark delivered while shipment status is '{shipment.status}'.",
            code="invalid_state",
        )
    mark_delivered(order, actor=actor)
    shipment.status = ShipmentStatus.DELIVERED
    shipment.delivered_at = timezone.now()
    shipment.save(update_fields=["status", "delivered_at", "updated_at"])
    DeliveryRecord.objects.create(
        shipment=shipment, status=ShipmentStatus.DELIVERED, note=note, actor=actor
    )

    from apps.notifications.models import NotificationType
    from apps.notifications.services import notify
    from apps.organizations.selectors import organization_owner

    notify(
        organization_owner(order.customer_organization),
        notif_type=NotificationType.ORDER_DELIVERED,
        title="Order delivered",
        body=f"Order {order.public_id} has been delivered.",
    )
    return shipment


@transaction.atomic
def mark_shipment_delivery_failed(order: Order, *, actor, reason: str) -> Shipment:
    from apps.orders.services import mark_delivery_failed

    shipment = _active_shipment(order)
    if shipment.status not in {ShipmentStatus.DISPATCHED, ShipmentStatus.IN_TRANSIT}:
        raise ValidationError(
            f"Cannot mark delivery failed while shipment status is '{shipment.status}'.",
            code="invalid_state",
        )
    mark_delivery_failed(order, actor=actor, reason=reason)
    shipment.status = ShipmentStatus.DELIVERY_FAILED
    shipment.failure_reason = reason
    shipment.save(update_fields=["status", "failure_reason", "updated_at"])
    DeliveryRecord.objects.create(
        shipment=shipment, status=ShipmentStatus.DELIVERY_FAILED, note=reason, actor=actor
    )
    return shipment


@transaction.atomic
def redispatch_order(
    order: Order, *, carrier_name: str = "", tracking_reference: str = "", actor
) -> Shipment:
    """A failed delivery gets a brand-new ``Shipment`` row, not a reused one -
    the failed attempt's history stays intact."""
    from apps.orders.services import mark_redispatched

    order = mark_redispatched(order, actor=actor)
    shipment = Shipment.objects.create(
        order=order,
        status=ShipmentStatus.DISPATCHED,
        carrier_name=carrier_name,
        tracking_reference=tracking_reference,
    )
    DeliveryRecord.objects.create(
        shipment=shipment, status=ShipmentStatus.DISPATCHED, note="Redispatched", actor=actor
    )
    return shipment


@transaction.atomic
def complete_order(order: Order, *, actor) -> Order:
    from apps.notifications.models import NotificationType
    from apps.notifications.services import notify
    from apps.orders.services import mark_completed
    from apps.organizations.selectors import organization_owner

    order = mark_completed(order, actor=actor)
    notify(
        organization_owner(order.seller_profile.organization),
        notif_type=NotificationType.ORDER_COMPLETED,
        title="Order completed",
        body=f"Order {order.public_id} has been marked complete by the customer.",
    )
    return order
