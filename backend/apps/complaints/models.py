from django.conf import settings
from django.db import models

from apps.core.models import TimeStampedModel
from apps.orders.models import Order


class ComplaintStatus(models.TextChoices):
    OPEN = "open", "Open"
    IN_REVIEW = "in_review", "In review"
    RESOLVED = "resolved", "Resolved"
    REJECTED = "rejected", "Rejected"


class ComplaintRaisedBy(models.TextChoices):
    CUSTOMER = "customer", "Customer"
    SELLER = "seller", "Seller"


class Complaint(TimeStampedModel):
    """A customer- or seller-raised issue on an order (D-14), resolved only by
    Super Admin intervention - no automated refund/payout action exists or is
    triggered by a resolution (matches the existing scope boundary: manual
    settlement only, same as ``SellerPayout``). D-14: raisable only once the
    order has reached ``delivered`` or ``completed`` - validated in
    ``services.raise_complaint``, not here."""

    public_id = models.CharField(max_length=20, unique=True, editable=False)
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="complaints")
    raised_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    raised_by_role = models.CharField(max_length=10, choices=ComplaintRaisedBy.choices)
    description = models.CharField(max_length=2000)
    status = models.CharField(
        max_length=10, choices=ComplaintStatus.choices, default=ComplaintStatus.OPEN
    )
    resolution_note = models.CharField(max_length=1000, blank=True)
    resolved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(status__in=ComplaintStatus.values),
                name="complaint_status_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(raised_by_role__in=ComplaintRaisedBy.values),
                name="complaint_raised_by_role_valid",
            ),
        ]
        indexes = [
            models.Index(fields=["order", "status"], name="complaint_order_status_idx"),
            models.Index(fields=["status", "-created_at"], name="complaint_status_idx"),
        ]

    def __str__(self) -> str:
        return self.public_id
