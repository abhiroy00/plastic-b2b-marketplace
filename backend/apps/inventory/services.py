from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.sellers.models import SellerProfile, SellerVerificationStatus

from .models import (
    Inventory,
    InventoryTransaction,
    InventoryTransactionType,
    ListingStatus,
    SellerListing,
)

_EDITABLE_FIELDS = [
    "price_per_kg",
    "display_unit",
    "moq_kg",
    "packaging",
    "lead_time_days",
    "hsn_code",
]


@transaction.atomic
def create_listing(seller_profile: SellerProfile, data: dict) -> SellerListing:
    if seller_profile.status != SellerVerificationStatus.APPROVED:
        raise ValidationError(
            "Only an approved, verified seller may create a listing.", code="seller_not_approved"
        )
    listing = SellerListing.objects.create(seller_profile=seller_profile, **data)
    Inventory.objects.create(listing=listing)
    return listing


@transaction.atomic
def update_listing(listing: SellerListing, data: dict) -> SellerListing:
    for field in _EDITABLE_FIELDS:
        if field in data:
            setattr(listing, field, data[field])
    listing.save(update_fields=[f for f in _EDITABLE_FIELDS if f in data] + ["updated_at"])
    return listing


def _require_status(listing: SellerListing, allowed: set[str]) -> None:
    if listing.status not in allowed:
        raise ValidationError(
            f"Cannot perform this action while status is '{listing.status}'.", code="invalid_state"
        )


@transaction.atomic
def approve_listing(listing: SellerListing, *, actor) -> SellerListing:
    _require_status(listing, {ListingStatus.PENDING_APPROVAL})
    listing.status = ListingStatus.APPROVED
    listing.reviewed_at = timezone.now()
    listing.reviewed_by = actor
    listing.rejection_reason = ""
    listing.save(
        update_fields=["status", "reviewed_at", "reviewed_by", "rejection_reason", "updated_at"]
    )
    return listing


@transaction.atomic
def reject_listing(listing: SellerListing, *, actor, reason: str) -> SellerListing:
    _require_status(listing, {ListingStatus.PENDING_APPROVAL})
    listing.status = ListingStatus.REJECTED
    listing.reviewed_at = timezone.now()
    listing.reviewed_by = actor
    listing.rejection_reason = reason
    listing.save(
        update_fields=["status", "reviewed_at", "reviewed_by", "rejection_reason", "updated_at"]
    )
    return listing


@transaction.atomic
def set_listing_active(listing: SellerListing, *, is_active: bool) -> SellerListing:
    _require_status(listing, {ListingStatus.APPROVED})
    listing.is_active = is_active
    listing.save(update_fields=["is_active", "updated_at"])
    return listing


@transaction.atomic
def adjust_inventory(
    listing: SellerListing, *, change_kg: Decimal, transaction_type: str, note: str, actor
) -> InventoryTransaction:
    """Row-locked stock adjustment with an append-only ledger entry (CLAUDE.md:
    row-level locking + idempotency for inventory)."""
    inventory = Inventory.objects.select_for_update().get(listing=listing)
    new_balance = inventory.quantity_available_kg + change_kg
    if new_balance < 0:
        raise ValidationError("This adjustment would make stock negative.", code="negative_stock")
    inventory.quantity_available_kg = new_balance
    inventory.save(update_fields=["quantity_available_kg", "updated_at"])
    return InventoryTransaction.objects.create(
        inventory=inventory,
        transaction_type=transaction_type,
        change_kg=change_kg,
        balance_after_kg=new_balance,
        note=note,
        created_by=actor,
    )


@transaction.atomic
def reserve_inventory(
    listing: SellerListing, *, quantity_kg: Decimal, actor, note: str = "Reserved for order"
) -> InventoryTransaction:
    """Row-locked: moves stock from available to reserved (Phase 8, order
    confirmation) - called inside the same transaction as the order row's
    creation, never on its own."""
    inventory = Inventory.objects.select_for_update().get(listing=listing)
    if inventory.quantity_available_kg < quantity_kg:
        raise ValidationError("Insufficient available stock to reserve.", code="insufficient_stock")
    inventory.quantity_available_kg -= quantity_kg
    inventory.reserved_kg += quantity_kg
    inventory.save(update_fields=["quantity_available_kg", "reserved_kg", "updated_at"])
    return InventoryTransaction.objects.create(
        inventory=inventory,
        transaction_type=InventoryTransactionType.RESERVE,
        change_kg=-quantity_kg,
        balance_after_kg=inventory.quantity_available_kg,
        note=note,
        created_by=actor,
    )


@transaction.atomic
def release_inventory(
    listing: SellerListing, *, quantity_kg: Decimal, actor, note: str = "Order cancelled"
) -> InventoryTransaction:
    """Row-locked: returns previously reserved stock to available (Phase 8,
    order cancellation)."""
    inventory = Inventory.objects.select_for_update().get(listing=listing)
    inventory.quantity_available_kg += quantity_kg
    inventory.reserved_kg = max(Decimal("0"), inventory.reserved_kg - quantity_kg)
    inventory.save(update_fields=["quantity_available_kg", "reserved_kg", "updated_at"])
    return InventoryTransaction.objects.create(
        inventory=inventory,
        transaction_type=InventoryTransactionType.RELEASE,
        change_kg=quantity_kg,
        balance_after_kg=inventory.quantity_available_kg,
        note=note,
        created_by=actor,
    )
