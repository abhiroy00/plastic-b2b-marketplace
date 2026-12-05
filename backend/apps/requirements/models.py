from django.conf import settings
from django.db import models

from apps.catalog.models import MaterialCategory, MaterialGrade
from apps.core.models import TimeStampedModel
from apps.organizations.models import Organization


class RequirementStatus(models.TextChoices):
    SUBMITTED = "submitted", "Submitted"
    ASSIGNED = "assigned", "Assigned to seller(s)"
    ACCEPTED = "accepted", "Accepted by a seller"
    CANCELLED = "cancelled", "Cancelled"


class RequirementBookingMode(models.TextChoices):
    MODE_A = "mode_a", "Admin-assisted assignment"
    MODE_B = "mode_b", "Customer-selected seller"


class Requirement(TimeStampedModel):
    """A customer's request for quotation (Booking Mode A). Quantities/prices are
    canonical per kilogram (D-15). The customer's identity is withheld from the
    assigned seller until an order is confirmed (D-05, Phase 5 scope) - only
    ``public_id`` is ever shown to a seller, never the customer's organisation
    name or contact details."""

    public_id = models.CharField(max_length=20, unique=True, editable=False)
    customer_organization = models.ForeignKey(
        Organization, on_delete=models.PROTECT, related_name="requirements"
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
    )
    category = models.ForeignKey(
        MaterialCategory, on_delete=models.PROTECT, related_name="requirements"
    )
    grade = models.ForeignKey(
        MaterialGrade,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="requirements",
    )
    quantity_kg = models.DecimalField(max_digits=14, decimal_places=3)
    target_price_per_kg = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True
    )
    delivery_city = models.CharField(max_length=100, blank=True)
    delivery_state = models.CharField(max_length=100, blank=True)
    notes = models.CharField(max_length=1000, blank=True)
    status = models.CharField(
        max_length=20, choices=RequirementStatus.choices, default=RequirementStatus.SUBMITTED
    )
    booking_mode = models.CharField(
        max_length=10,
        choices=RequirementBookingMode.choices,
        default=RequirementBookingMode.MODE_A,
    )
    is_escalated = models.BooleanField(default=False)
    escalation_note = models.CharField(max_length=500, blank=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)
    cancelled_reason = models.CharField(max_length=500, blank=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(status__in=RequirementStatus.values),
                name="requirement_status_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(quantity_kg__gt=0), name="requirement_quantity_gt_0"
            ),
            models.CheckConstraint(
                condition=models.Q(booking_mode__in=RequirementBookingMode.values),
                name="requirement_booking_mode_valid",
            ),
        ]
        indexes = [
            models.Index(fields=["status", "-created_at"], name="requirement_status_idx"),
            models.Index(
                fields=["customer_organization", "status"], name="requirement_org_status_idx"
            ),
        ]

    def __str__(self) -> str:
        return self.public_id


class RequirementStatusHistory(TimeStampedModel):
    """Append-only trail of requirement state transitions."""

    requirement = models.ForeignKey(
        Requirement, on_delete=models.CASCADE, related_name="status_history"
    )
    from_status = models.CharField(max_length=20, choices=RequirementStatus.choices, blank=True)
    to_status = models.CharField(max_length=20, choices=RequirementStatus.choices)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    reason = models.CharField(max_length=500, blank=True)

    class Meta:
        indexes = [models.Index(fields=["requirement", "-created_at"], name="requirement_hist_idx")]

    def __str__(self) -> str:
        return f"{self.from_status} -> {self.to_status}"
