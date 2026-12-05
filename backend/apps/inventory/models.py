from django.conf import settings
from django.db import models

from apps.catalog.models import MaterialGrade
from apps.core.models import TimeStampedModel
from apps.sellers.models import SellerProfile


class ListingUnit(models.TextChoices):
    KG = "kg", "Kilogram"
    MT = "mt", "Metric Ton"


class ListingStatus(models.TextChoices):
    PENDING_APPROVAL = "pending_approval", "Pending approval"
    APPROVED = "approved", "Approved"
    REJECTED = "rejected", "Rejected"


class SellerListing(TimeStampedModel):
    """A seller's offer of one material grade. Quantities/prices are canonical per
    kilogram (D-15); ``display_unit`` only controls how the seller prefers to show it."""

    seller_profile = models.ForeignKey(
        SellerProfile, on_delete=models.CASCADE, related_name="listings"
    )
    grade = models.ForeignKey(MaterialGrade, on_delete=models.PROTECT, related_name="listings")
    price_per_kg = models.DecimalField(max_digits=12, decimal_places=2)
    display_unit = models.CharField(
        max_length=5, choices=ListingUnit.choices, default=ListingUnit.KG
    )
    moq_kg = models.DecimalField(max_digits=12, decimal_places=3)
    packaging = models.CharField(max_length=100, blank=True)
    lead_time_days = models.PositiveSmallIntegerField(default=0)
    hsn_code = models.CharField(max_length=20, blank=True)
    status = models.CharField(
        max_length=20, choices=ListingStatus.choices, default=ListingStatus.PENDING_APPROVAL
    )
    rejection_reason = models.CharField(max_length=500, blank=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(price_per_kg__gt=0), name="listing_price_positive"
            ),
            models.CheckConstraint(condition=models.Q(moq_kg__gt=0), name="listing_moq_positive"),
            models.CheckConstraint(
                condition=models.Q(status__in=ListingStatus.values), name="listing_status_valid"
            ),
        ]
        indexes = [
            models.Index(fields=["status", "is_active", "grade"], name="listing_browse_idx"),
            models.Index(fields=["seller_profile", "status"], name="listing_seller_status_idx"),
        ]

    def __str__(self) -> str:
        return f"{self.seller_profile.organization_id} - {self.grade}"


class Inventory(TimeStampedModel):
    listing = models.OneToOneField(
        SellerListing, on_delete=models.CASCADE, related_name="inventory"
    )
    quantity_available_kg = models.DecimalField(max_digits=14, decimal_places=3, default=0)
    reserved_kg = models.DecimalField(max_digits=14, decimal_places=3, default=0)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(quantity_available_kg__gte=0), name="inventory_qty_gte_0"
            ),
            models.CheckConstraint(
                condition=models.Q(reserved_kg__gte=0), name="inventory_reserved_gte_0"
            ),
        ]

    def __str__(self) -> str:
        return f"Inventory for listing {self.listing_id}"


class InventoryTransactionType(models.TextChoices):
    RESTOCK = "restock", "Restock"
    ADJUSTMENT = "adjustment", "Manual adjustment"
    RESERVE = "reserve", "Reserved for order"
    RELEASE = "release", "Released (order cancelled)"


class InventoryTransaction(TimeStampedModel):
    """Append-only stock ledger, including order reservation/release (Phase 8)."""

    inventory = models.ForeignKey(Inventory, on_delete=models.CASCADE, related_name="transactions")
    transaction_type = models.CharField(max_length=20, choices=InventoryTransactionType.choices)
    change_kg = models.DecimalField(max_digits=14, decimal_places=3)
    balance_after_kg = models.DecimalField(max_digits=14, decimal_places=3)
    note = models.CharField(max_length=300, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )

    class Meta:
        indexes = [models.Index(fields=["inventory", "-created_at"], name="inventory_txn_idx")]

    def __str__(self) -> str:
        return f"{self.transaction_type} {self.change_kg} kg"
