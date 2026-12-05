from django.conf import settings
from django.db import models

from apps.assignments.models import RequirementAssignment
from apps.core.models import TimeStampedModel
from apps.inventory.models import SellerListing


class QuotationStatus(models.TextChoices):
    SUBMITTED = "submitted", "Submitted"
    REVISION_REQUESTED = "revision_requested", "Revision requested"
    SHARED = "shared", "Shared with customer"
    APPROVED = "approved", "Approved by customer"
    REJECTED = "rejected", "Rejected by customer"
    EXPIRED = "expired", "Expired"


DEFAULT_VALIDITY_DAYS = 7  # D-08: fixed 7-day validity, platform-wide


class Quotation(TimeStampedModel):
    """A seller's quote against one accepted assignment (FR-QT). One quotation
    row per assignment - a revision reuses the row and increments ``version``
    rather than creating a new one, so its full history stays in
    ``QuotationStatusHistory``. Only visible to the customer once ``status`` is
    ``shared`` or later (D-06: the seller is identified to the customer by
    public ID only, never organisation name - see ``apps.organizations.
    selectors.owner_public_id``)."""

    public_id = models.CharField(max_length=20, unique=True, editable=False)
    assignment = models.OneToOneField(
        RequirementAssignment, on_delete=models.CASCADE, related_name="quotation"
    )
    listing = models.ForeignKey(
        SellerListing,
        on_delete=models.PROTECT,
        related_name="quotations",
        help_text="The seller's exact listing being quoted from - Phase 8 reserves "
        "inventory against this listing when the order is confirmed.",
    )
    version = models.PositiveIntegerField(default=1)
    status = models.CharField(
        max_length=20, choices=QuotationStatus.choices, default=QuotationStatus.SUBMITTED
    )
    price_per_kg = models.DecimalField(max_digits=12, decimal_places=2)
    quantity_kg = models.DecimalField(max_digits=14, decimal_places=3)
    delivery_terms = models.CharField(max_length=500, blank=True)
    payment_terms = models.CharField(max_length=500, blank=True)
    notes = models.CharField(max_length=1000, blank=True)
    revision_note = models.CharField(max_length=500, blank=True)
    rejection_reason = models.CharField(max_length=500, blank=True)
    shared_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    responded_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(status__in=QuotationStatus.values),
                name="quotation_status_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(price_per_kg__gt=0), name="quotation_price_gt_0"
            ),
            models.CheckConstraint(
                condition=models.Q(quantity_kg__gt=0), name="quotation_quantity_gt_0"
            ),
        ]
        indexes = [
            models.Index(fields=["status", "-created_at"], name="quotation_status_idx"),
            models.Index(fields=["status", "expires_at"], name="quotation_expiry_idx"),
        ]

    def __str__(self) -> str:
        return f"{self.public_id} v{self.version} ({self.status})"

    @property
    def requirement(self):
        return self.assignment.requirement

    @property
    def seller_profile(self):
        return self.assignment.seller_profile


class QuotationStatusHistory(TimeStampedModel):
    """Append-only trail of quotation state transitions (incl. each revision)."""

    quotation = models.ForeignKey(
        Quotation, on_delete=models.CASCADE, related_name="status_history"
    )
    from_status = models.CharField(max_length=20, choices=QuotationStatus.choices, blank=True)
    to_status = models.CharField(max_length=20, choices=QuotationStatus.choices)
    version = models.PositiveIntegerField()
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    reason = models.CharField(max_length=500, blank=True)

    class Meta:
        indexes = [models.Index(fields=["quotation", "-created_at"], name="quotation_hist_idx")]

    def __str__(self) -> str:
        return f"{self.from_status} -> {self.to_status} (v{self.version})"
