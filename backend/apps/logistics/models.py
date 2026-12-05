from django.conf import settings
from django.db import models

from apps.core.models import TimeStampedModel
from apps.orders.models import Order


class ShipmentStatus(models.TextChoices):
    DISPATCHED = "dispatched", "Dispatched"
    IN_TRANSIT = "in_transit", "In transit"
    DELIVERED = "delivered", "Delivered"
    DELIVERY_FAILED = "delivery_failed", "Delivery failed"


class Shipment(TimeStampedModel):
    """One dispatch attempt for an ``Order`` (FR-LOG-01). An order may have
    more than one ``Shipment`` over its life - a failed delivery is
    redispatched as a *new* row, so the full attempt history is kept
    (``ForeignKey``, not ``OneToOneField``, unlike Phase 8/9's Order/Payment
    pattern). No courier/ERP integration exists or is planned without further
    approval (CLAUDE.md scope boundary) - ``carrier_name``/
    ``tracking_reference`` are free-text fields entered by whoever dispatches
    (the seller, or Super Admin as override), not fed by a real carrier API.
    No delivery address is stored here: D-05's legal delivery-exception list
    is still a separate open decision, so this phase deliberately tracks
    shipment status only, never an address."""

    order = models.ForeignKey(Order, on_delete=models.PROTECT, related_name="shipments")
    status = models.CharField(
        max_length=20, choices=ShipmentStatus.choices, default=ShipmentStatus.DISPATCHED
    )
    carrier_name = models.CharField(max_length=200, blank=True)
    tracking_reference = models.CharField(max_length=200, blank=True)
    dispatched_at = models.DateTimeField(auto_now_add=True)
    delivered_at = models.DateTimeField(null=True, blank=True)
    failure_reason = models.CharField(max_length=500, blank=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(status__in=ShipmentStatus.values),
                name="shipment_status_valid",
            ),
        ]
        indexes = [
            models.Index(fields=["order", "-created_at"], name="shipment_order_idx"),
            models.Index(fields=["status", "-created_at"], name="shipment_status_idx"),
        ]

    def __str__(self) -> str:
        return f"Shipment for {self.order.public_id} ({self.status})"


class DeliveryRecord(TimeStampedModel):
    """Append-only tracking log for a ``Shipment`` - mirrors the
    ``OrderStatusHistory`` pattern used since Phase 8."""

    shipment = models.ForeignKey(
        Shipment, on_delete=models.CASCADE, related_name="delivery_records"
    )
    status = models.CharField(max_length=20, choices=ShipmentStatus.choices)
    note = models.CharField(max_length=500, blank=True)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )

    class Meta:
        indexes = [models.Index(fields=["shipment", "-created_at"], name="delivery_rec_idx")]

    def __str__(self) -> str:
        return f"{self.shipment_id} -> {self.status}"
