"""Synthetic test data only. Phase 4: seller listings and stock ledger."""

from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError

from apps.inventory.models import Inventory, InventoryTransactionType, ListingStatus, SellerListing
from apps.inventory.services import (
    adjust_inventory,
    approve_listing,
    create_listing,
    reject_listing,
    set_listing_active,
    update_listing,
)
from apps.sellers.models import SellerVerificationStatus

from .factories import AdminFactory, MaterialGradeFactory

pytestmark = pytest.mark.django_db

MINE_URL = "/api/v1/listings/mine/"
BROWSE_URL = "/api/v1/listings/"
ADMIN_URL = "/api/v1/listings/admin/"


def _listing_data(grade):
    return {"grade": grade.id, "price_per_kg": "95.50", "moq_kg": "100.000"}


# --- Service layer -----------------------------------------------------------------


def test_create_listing_requires_an_approved_seller(approved_seller):
    _, profile = approved_seller
    profile.status = SellerVerificationStatus.PENDING_SUBMISSION
    profile.save(update_fields=["status"])
    grade = MaterialGradeFactory()
    with pytest.raises(ValidationError):
        create_listing(
            profile, {"grade": grade, "price_per_kg": Decimal("10"), "moq_kg": Decimal("1")}
        )


def test_create_listing_creates_a_zero_inventory_row(approved_seller):
    _, profile = approved_seller
    grade = MaterialGradeFactory()
    listing = create_listing(
        profile, {"grade": grade, "price_per_kg": Decimal("10"), "moq_kg": Decimal("1")}
    )
    assert listing.status == ListingStatus.PENDING_APPROVAL
    assert Inventory.objects.get(listing=listing).quantity_available_kg == 0


def test_approve_requires_pending_approval(approved_seller):
    _, profile = approved_seller
    grade = MaterialGradeFactory()
    listing = create_listing(
        profile, {"grade": grade, "price_per_kg": Decimal("10"), "moq_kg": Decimal("1")}
    )
    admin = AdminFactory()
    approve_listing(listing, actor=admin)
    with pytest.raises(ValidationError):
        approve_listing(listing, actor=admin)


def test_reject_sets_reason(approved_seller):
    _, profile = approved_seller
    grade = MaterialGradeFactory()
    listing = create_listing(
        profile, {"grade": grade, "price_per_kg": Decimal("10"), "moq_kg": Decimal("1")}
    )
    admin = AdminFactory()
    listing = reject_listing(listing, actor=admin, reason="Price looks wrong")
    assert listing.status == ListingStatus.REJECTED
    assert listing.rejection_reason == "Price looks wrong"


def test_set_active_requires_approved_status(approved_seller):
    _, profile = approved_seller
    grade = MaterialGradeFactory()
    listing = create_listing(
        profile, {"grade": grade, "price_per_kg": Decimal("10"), "moq_kg": Decimal("1")}
    )
    with pytest.raises(ValidationError):
        set_listing_active(listing, is_active=False)
    approve_listing(listing, actor=AdminFactory())
    listing = set_listing_active(listing, is_active=False)
    assert listing.is_active is False


def test_update_listing_changes_only_editable_fields(approved_seller):
    _, profile = approved_seller
    grade = MaterialGradeFactory()
    listing = create_listing(
        profile, {"grade": grade, "price_per_kg": Decimal("10"), "moq_kg": Decimal("1")}
    )
    update_listing(listing, {"price_per_kg": Decimal("12.50")})
    listing.refresh_from_db()
    assert listing.price_per_kg == Decimal("12.50")
    assert listing.grade_id == grade.id


def test_adjust_inventory_restock_and_ledger(approved_seller):
    _, profile = approved_seller
    grade = MaterialGradeFactory()
    listing = create_listing(
        profile, {"grade": grade, "price_per_kg": Decimal("10"), "moq_kg": Decimal("1")}
    )
    txn = adjust_inventory(
        listing,
        change_kg=Decimal("500"),
        transaction_type=InventoryTransactionType.RESTOCK,
        note="Initial stock",
        actor=None,
    )
    assert txn.balance_after_kg == Decimal("500.000")
    listing.inventory.refresh_from_db()
    assert listing.inventory.quantity_available_kg == Decimal("500.000")


def test_adjust_inventory_rejects_negative_balance(approved_seller):
    _, profile = approved_seller
    grade = MaterialGradeFactory()
    listing = create_listing(
        profile, {"grade": grade, "price_per_kg": Decimal("10"), "moq_kg": Decimal("1")}
    )
    with pytest.raises(ValidationError):
        adjust_inventory(
            listing,
            change_kg=Decimal("-10"),
            transaction_type=InventoryTransactionType.ADJUSTMENT,
            note="",
            actor=None,
        )


# --- API: seller self-service --------------------------------------------------------


def test_customer_cannot_create_a_listing(client, do_login, csrf, customer):
    grade = MaterialGradeFactory()
    do_login(client, customer)
    r = client.post(MINE_URL, _listing_data(grade), format="json", **csrf(client))
    assert r.status_code == 403


def test_unapproved_seller_cannot_create_a_listing(client, do_login, csrf, seller):
    grade = MaterialGradeFactory()
    do_login(client, seller)
    r = client.post(MINE_URL, _listing_data(grade), format="json", **csrf(client))
    assert r.status_code == 400


def test_approved_seller_can_create_and_list_own_listings(client, do_login, csrf, approved_seller):
    user, _ = approved_seller
    grade = MaterialGradeFactory()
    do_login(client, user)
    r = client.post(MINE_URL, _listing_data(grade), format="json", **csrf(client))
    assert r.status_code == 201, r.json()
    assert r.json()["status"] == ListingStatus.PENDING_APPROVAL

    r = client.get(MINE_URL)
    assert r.status_code == 200
    assert len(r.json()) == 1


def test_seller_cannot_see_or_edit_another_sellers_listing(client, do_login, csrf, approved_seller):
    from apps.organizations.models import MembershipRole, OrganizationType
    from apps.organizations.services import add_member
    from apps.sellers.services import get_or_create_seller_profile

    from .factories import OrganizationFactory, SellerFactory

    _user, profile = approved_seller
    grade = MaterialGradeFactory()
    listing = create_listing(
        profile, {"grade": grade, "price_per_kg": Decimal("10"), "moq_kg": Decimal("1")}
    )

    other_user = SellerFactory()
    other_org = OrganizationFactory(org_type=OrganizationType.SELLER)
    add_member(other_org, other_user, MembershipRole.OWNER)
    other_profile = get_or_create_seller_profile(other_org)
    other_profile.status = SellerVerificationStatus.APPROVED
    other_profile.save(update_fields=["status"])

    do_login(client, other_user)
    r = client.get(f"{MINE_URL}{listing.id}/")
    assert r.status_code == 403
    r = client.patch(
        f"{MINE_URL}{listing.id}/", {"price_per_kg": "1"}, format="json", **csrf(client)
    )
    assert r.status_code == 403


def test_browse_hides_pending_and_shows_approved(client, do_login, approved_seller, customer):
    _user, profile = approved_seller
    grade = MaterialGradeFactory()
    pending = create_listing(
        profile, {"grade": grade, "price_per_kg": Decimal("10"), "moq_kg": Decimal("1")}
    )
    approved = create_listing(
        profile,
        {
            "grade": MaterialGradeFactory(category=grade.category),
            "price_per_kg": Decimal("20"),
            "moq_kg": Decimal("1"),
        },
    )
    approve_listing(approved, actor=AdminFactory())

    do_login(client, customer)
    r = client.get(BROWSE_URL)
    assert r.status_code == 200
    ids = [item["id"] for item in r.json()["results"]]
    assert str(approved.id) in ids
    assert str(pending.id) not in ids


def test_browse_exposes_seller_profile_id_for_mode_b_selection(
    client, do_login, approved_seller, customer
):
    """Phase 6: the browse view exposes seller_profile_id so the customer can
    submit a Mode B requirement directly to this seller."""
    _user, profile = approved_seller
    grade = MaterialGradeFactory()
    listing = create_listing(
        profile, {"grade": grade, "price_per_kg": Decimal("10"), "moq_kg": Decimal("1")}
    )
    approve_listing(listing, actor=AdminFactory())

    do_login(client, customer)
    r = client.get(BROWSE_URL)
    assert r.status_code == 200
    item = next(i for i in r.json()["results"] if i["id"] == str(listing.id))
    assert item["seller_profile_id"] == str(profile.id)


def test_browse_filters_by_price_range(client, do_login, approved_seller, customer):
    _, profile = approved_seller
    grade = MaterialGradeFactory()
    cheap = create_listing(
        profile, {"grade": grade, "price_per_kg": Decimal("10"), "moq_kg": Decimal("1")}
    )
    pricey = create_listing(
        profile,
        {
            "grade": MaterialGradeFactory(category=grade.category),
            "price_per_kg": Decimal("500"),
            "moq_kg": Decimal("1"),
        },
    )
    admin = AdminFactory()
    approve_listing(cheap, actor=admin)
    approve_listing(pricey, actor=admin)

    do_login(client, customer)
    r = client.get(BROWSE_URL, {"max_price": "50"})
    ids = [item["id"] for item in r.json()["results"]]
    assert str(cheap.id) in ids
    assert str(pricey.id) not in ids


def test_browse_never_exposes_reviewer_or_rejection_fields(
    client, do_login, approved_seller, customer
):
    _, profile = approved_seller
    grade = MaterialGradeFactory()
    listing = create_listing(
        profile, {"grade": grade, "price_per_kg": Decimal("10"), "moq_kg": Decimal("1")}
    )
    approve_listing(listing, actor=AdminFactory())
    do_login(client, customer)
    r = client.get(BROWSE_URL)
    body = r.json()["results"][0]
    assert "status" not in body
    assert "reviewed_by" not in body
    assert "rejection_reason" not in body


def test_seller_adjusts_stock_and_reads_ledger(client, do_login, csrf, approved_seller):
    user, profile = approved_seller
    grade = MaterialGradeFactory()
    listing = create_listing(
        profile, {"grade": grade, "price_per_kg": Decimal("10"), "moq_kg": Decimal("1")}
    )
    do_login(client, user)
    r = client.post(
        f"{MINE_URL}{listing.id}/inventory/",
        {"change_kg": "250", "transaction_type": "restock"},
        format="json",
        **csrf(client),
    )
    assert r.status_code == 201, r.json()
    assert r.json()["quantity_available_kg"] == "250.000"

    r = client.get(f"{MINE_URL}{listing.id}/inventory/")
    assert r.status_code == 200
    assert len(r.json()) == 1


# --- API: admin review ----------------------------------------------------------------


def test_admin_can_approve_and_then_seller_browse_shows_it(client, do_login, csrf, approved_seller):
    _user, profile = approved_seller
    grade = MaterialGradeFactory()
    listing = create_listing(
        profile, {"grade": grade, "price_per_kg": Decimal("10"), "moq_kg": Decimal("1")}
    )
    admin = AdminFactory()
    do_login(client, admin)
    r = client.post(f"{ADMIN_URL}{listing.id}/approve/", **csrf(client))
    assert r.status_code == 200
    assert r.json()["status"] == ListingStatus.APPROVED
    assert r.json()["reviewed_by_public_id"] == admin.public_id


def test_admin_reject_requires_reason(client, do_login, csrf, approved_seller):
    _, profile = approved_seller
    grade = MaterialGradeFactory()
    listing = create_listing(
        profile, {"grade": grade, "price_per_kg": Decimal("10"), "moq_kg": Decimal("1")}
    )
    admin = AdminFactory()
    do_login(client, admin)
    r = client.post(f"{ADMIN_URL}{listing.id}/reject/", {}, format="json", **csrf(client))
    assert r.status_code == 400


def test_seller_cannot_reach_admin_endpoints(client, do_login, csrf, approved_seller):
    user, profile = approved_seller
    grade = MaterialGradeFactory()
    listing = create_listing(
        profile, {"grade": grade, "price_per_kg": Decimal("10"), "moq_kg": Decimal("1")}
    )
    do_login(client, user)
    r = client.post(f"{ADMIN_URL}{listing.id}/approve/", **csrf(client))
    assert r.status_code == 403


def test_listing_count_sanity(db):
    assert SellerListing.objects.count() == 0


def test_seller_can_update_activate_and_deactivate_own_listing(
    client, do_login, csrf, approved_seller
):
    user, profile = approved_seller
    grade = MaterialGradeFactory()
    listing = create_listing(
        profile, {"grade": grade, "price_per_kg": Decimal("10"), "moq_kg": Decimal("1")}
    )
    approve_listing(listing, actor=AdminFactory())
    do_login(client, user)

    r = client.patch(
        f"{MINE_URL}{listing.id}/", {"price_per_kg": "15.00"}, format="json", **csrf(client)
    )
    assert r.status_code == 200
    assert r.json()["price_per_kg"] == "15.00"

    r = client.post(f"{MINE_URL}{listing.id}/deactivate/", **csrf(client))
    assert r.status_code == 200
    assert r.json()["is_active"] is False

    r = client.post(f"{MINE_URL}{listing.id}/activate/", **csrf(client))
    assert r.status_code == 200
    assert r.json()["is_active"] is True


def test_browse_filters_by_category_and_grade(client, do_login, approved_seller, customer):
    _, profile = approved_seller
    grade_a = MaterialGradeFactory()
    grade_b = MaterialGradeFactory()
    admin = AdminFactory()
    listing_a = approve_listing(
        create_listing(
            profile, {"grade": grade_a, "price_per_kg": Decimal("10"), "moq_kg": Decimal("1")}
        ),
        actor=admin,
    )
    listing_b = approve_listing(
        create_listing(
            profile, {"grade": grade_b, "price_per_kg": Decimal("10"), "moq_kg": Decimal("1")}
        ),
        actor=admin,
    )

    do_login(client, customer)
    r = client.get(BROWSE_URL, {"grade": str(grade_a.id)})
    ids = [item["id"] for item in r.json()["results"]]
    assert str(listing_a.id) in ids
    assert str(listing_b.id) not in ids

    r = client.get(BROWSE_URL, {"category": str(grade_a.category_id)})
    ids = [item["id"] for item in r.json()["results"]]
    assert str(listing_a.id) in ids
    assert str(listing_b.id) not in ids


def test_browse_filters_by_numeric_specification_range(client, do_login, approved_seller, customer):
    from apps.catalog.models import AttributeDataType
    from apps.catalog.services import set_specification

    from .factories import MaterialAttributeFactory

    _, profile = approved_seller
    category = MaterialGradeFactory().category
    low_mfi_grade = MaterialGradeFactory(category=category)
    high_mfi_grade = MaterialGradeFactory(category=category)
    mfi = MaterialAttributeFactory(category=category, data_type=AttributeDataType.NUMBER)
    set_specification(low_mfi_grade, mfi, "2.0")
    set_specification(high_mfi_grade, mfi, "20.0")

    admin = AdminFactory()
    low_listing = approve_listing(
        create_listing(
            profile, {"grade": low_mfi_grade, "price_per_kg": Decimal("10"), "moq_kg": Decimal("1")}
        ),
        actor=admin,
    )
    high_listing = approve_listing(
        create_listing(
            profile,
            {"grade": high_mfi_grade, "price_per_kg": Decimal("10"), "moq_kg": Decimal("1")},
        ),
        actor=admin,
    )

    do_login(client, customer)
    r = client.get(BROWSE_URL, {"attribute": str(mfi.id), "min_value": "1", "max_value": "5"})
    ids = [item["id"] for item in r.json()["results"]]
    assert str(low_listing.id) in ids
    assert str(high_listing.id) not in ids
