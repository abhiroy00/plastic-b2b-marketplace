from django.conf import settings
from django.db import models

from apps.core.models import TimeStampedModel
from apps.inventory.models import SellerListing
from apps.organizations.models import Organization
from apps.quotations.models import Quotation
from apps.sellers.models import SellerProfile


class OrderStatus(models.TextChoices):
    CONFIRMED = "confirmed", "Confirmed"
    PAYMENT_PENDING = "payment_pending", "Payment pending"
    PAYMENT_FAILED = "payment_failed", "Payment failed"
    PROCESSING = "processing", "Processing"
    DISPATCHED = "dispatched", "Dispatched"
    IN_TRANSIT = "in_transit", "In transit"
    DELIVERED = "delivered", "Delivered"
    DELIVERY_FAILED = "delivery_failed", "Delivery failed"
    COMPLETED = "completed", "Completed"
    CANCELLED = "cancelled", "Cancelled"


_CANCELLABLE_STATUSES = {
    OrderStatus.CONFIRMED,
    OrderStatus.PAYMENT_PENDING,
    OrderStatus.PAYMENT_FAILED,
    OrderStatus.PROCESSING,
}


class Order(TimeStampedModel):
    """An order confirmed from an approved quotation (FR-ORD). D-09: stays
    ``payment_pending`` until payment is confirmed before moving to
    ``processing``. D-07: cancellable until dispatch (see
    ``_CANCELLABLE_STATUSES``) - from Phase 10, ``dispatched`` and later
    statuses are no longer cancellable; redispatch after a failed delivery
    returns the order to ``dispatched``, not a cancellable status. D-05: once
    an order exists, both sides see the other's organisation **name** only -
    phone, email, address and other contact details stay permanently hidden
    and admin-mediated; the physical delivery address itself is not modelled
    yet (the legal delivery-exception list in D-05 is still a separate open
    item), so Phase 10 tracks shipment status/carrier/tracking reference only,
    never an address."""

    public_id = models.CharField(max_length=20, unique=True, editable=False)
    quotation = models.OneToOneField(Quotation, on_delete=models.PROTECT, related_name="order")
    customer_organization = models.ForeignKey(
        Organization, on_delete=models.PROTECT, related_name="orders"
    )
    seller_profile = models.ForeignKey(
        SellerProfile, on_delete=models.PROTECT, related_name="orders"
    )
    listing = models.ForeignKey(SellerListing, on_delete=models.PROTECT, related_name="orders")
    quantity_kg = models.DecimalField(max_digits=14, decimal_places=3)
    price_per_kg = models.DecimalField(max_digits=12, decimal_places=2)
    total_amount = models.DecimalField(max_digits=14, decimal_places=2)
    status = models.CharField(
        max_length=20, choices=OrderStatus.choices, default=OrderStatus.CONFIRMED
    )
    payment_confirmed_at = models.DateTimeField(null=True, blank=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)
    cancelled_reason = models.CharField(max_length=500, blank=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(status__in=OrderStatus.values), name="order_status_valid"
            ),
            models.CheckConstraint(
                condition=models.Q(quantity_kg__gt=0), name="order_quantity_gt_0"
            ),
            models.CheckConstraint(condition=models.Q(price_per_kg__gt=0), name="order_price_gt_0"),
            models.CheckConstraint(condition=models.Q(total_amount__gt=0), name="order_total_gt_0"),
        ]
        indexes = [
            models.Index(fields=["status", "-created_at"], name="order_status_idx"),
            models.Index(
                fields=["customer_organization", "status"], name="order_customer_status_idx"
            ),
            models.Index(fields=["seller_profile", "status"], name="order_seller_status_idx"),
        ]

    def __str__(self) -> str:
        return f"{self.public_id} ({self.status})"

    @property
    def is_cancellable(self) -> bool:
        return self.status in _CANCELLABLE_STATUSES


class OrderStatusHistory(TimeStampedModel):
    """Append-only trail of order state transitions."""

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="status_history")
    from_status = models.CharField(max_length=20, choices=OrderStatus.choices, blank=True)
    to_status = models.CharField(max_length=20, choices=OrderStatus.choices)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    reason = models.CharField(max_length=500, blank=True)

    class Meta:
        indexes = [models.Index(fields=["order", "-created_at"], name="order_hist_idx")]

    def __str__(self) -> str:
        return f"{self.from_status} -> {self.to_status}"
