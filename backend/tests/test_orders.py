"""Synthetic test data only. Phase 8: order confirmation from an approved
quotation, inventory reservation/release, payment-state housekeeping (D-09:
manual confirmation for now - Razorpay arrives in Phase 9), and D-07
(cancellable until dispatch, which does not exist yet in this phase) /
D-05 (post-order organisation-name reveal, contact details still hidden)."""

from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError

from apps.assignments.services import accept_assignment, assign_sellers
from apps.inventory.models import InventoryTransactionType
from apps.inventory.services import adjust_inventory, approve_listing, create_listing
from apps.orders.models import Order, OrderStatus
from apps.orders.services import (
    cancel_order,
    confirm_order_from_quotation,
    mark_payment_confirmed,
    mark_payment_failed,
    retry_payment,
)
from apps.organizations.models import MembershipRole, OrganizationType
from apps.organizations.services import add_member
from apps.quotations.services import approve_quotation, share_quotation
from apps.quotations.services import submit_quotation as submit_quotation_service
from apps.requirements.services import submit_requirement
from apps.sellers.models import SellerVerificationStatus
from apps.sellers.services import get_or_create_seller_profile

from .factories import (
    CustomerFactory,
    MaterialCategoryFactory,
    MaterialGradeFactory,
    OrganizationFactory,
    SellerFactory,
)

pytestmark = pytest.mark.django_db

CUSTOMER_URL = "/api/v1/orders/mine/"
SELLER_URL = "/api/v1/orders/seller/"
ADMIN_URL = "/api/v1/orders/admin/"

QUOTE_DATA = {"price_per_kg": Decimal("95.50"), "quantity_kg": Decimal("500")}


def _seller_with_listing(grade, *, stock_kg=Decimal("1000")):
    user = SellerFactory()
    org = OrganizationFactory(org_type=OrganizationType.SELLER)
    add_member(org, user, MembershipRole.OWNER)
    profile = get_or_create_seller_profile(org)
    profile.status = SellerVerificationStatus.APPROVED
    profile.save(update_fields=["status"])
    listing = create_listing(
        profile, {"grade": grade, "price_per_kg": Decimal("10"), "moq_kg": Decimal("1")}
    )
    approve_listing(listing, actor=None)
    adjust_inventory(
        listing,
        change_kg=stock_kg,
        transaction_type=InventoryTransactionType.RESTOCK,
        note="Initial stock",
        actor=None,
    )
    return user, profile, listing


def _approved_quotation(customer_with_org, *, stock_kg=Decimal("1000")):
    """Builds a fully approved quotation (and therefore - via the Phase 7/8
    wiring in apps.quotations.services.approve_quotation - a confirmed Order)
    ready for Phase 8 tests to act on."""
    user, org = customer_with_org
    category = MaterialCategoryFactory()
    grade = MaterialGradeFactory(category=category)
    requirement = submit_requirement(
        org,
        created_by=user,
        data={"category": category, "grade": grade, "quantity_kg": QUOTE_DATA["quantity_kg"]},
    )
    seller_user, profile, listing = _seller_with_listing(grade, stock_kg=stock_kg)
    (assignment,) = assign_sellers(requirement, [profile], actor=None)
    accept_assignment(assignment, actor=None)
    quotation = submit_quotation_service(
        assignment, data=dict(QUOTE_DATA, listing=listing), actor=seller_user
    )
    quotation = share_quotation(quotation, actor=None)
    quotation = approve_quotation(quotation, actor=user)
    return user, org, seller_user, profile, listing, quotation


# --- Service layer: confirmation / idempotency / inventory --------------------------


def test_approving_a_quotation_confirms_an_order(customer_with_org):
    _, org, _, profile, listing, quotation = _approved_quotation(customer_with_org)

    order = Order.objects.get(quotation=quotation)
    assert order.customer_organization_id == org.id
    assert order.seller_profile_id == profile.id
    assert order.listing_id == listing.id
    assert order.status == OrderStatus.PAYMENT_PENDING
    assert order.total_amount == quotation.price_per_kg * quotation.quantity_kg
    year = order.created_at.year
    assert order.public_id.startswith(f"ORD-{year}-")


def test_order_confirmation_reserves_inventory(customer_with_org):
    _, _, _, _, listing, _ = _approved_quotation(customer_with_org, stock_kg=Decimal("1000"))

    listing.inventory.refresh_from_db()
    assert listing.inventory.quantity_available_kg == Decimal("500.000")
    assert listing.inventory.reserved_kg == Decimal("500.000")


def test_confirm_order_from_quotation_is_idempotent(customer_with_org):
    _, _, _, _, listing, quotation = _approved_quotation(customer_with_org)

    order_again = confirm_order_from_quotation(quotation, actor=None)
    order = Order.objects.get(quotation=quotation)
    assert order_again.id == order.id
    assert Order.objects.filter(quotation=quotation).count() == 1

    listing.inventory.refresh_from_db()
    assert listing.inventory.reserved_kg == Decimal("500.000")  # not double-reserved


def test_confirm_order_from_quotation_rejects_insufficient_stock(customer_with_org):
    user, org = customer_with_org
    category = MaterialCategoryFactory()
    grade = MaterialGradeFactory(category=category)
    requirement = submit_requirement(
        org,
        created_by=user,
        data={"category": category, "grade": grade, "quantity_kg": QUOTE_DATA["quantity_kg"]},
    )
    seller_user, profile, listing = _seller_with_listing(grade, stock_kg=Decimal("10"))
    (assignment,) = assign_sellers(requirement, [profile], actor=None)
    accept_assignment(assignment, actor=None)
    quotation = submit_quotation_service(
        assignment, data=dict(QUOTE_DATA, listing=listing), actor=seller_user
    )
    quotation = share_quotation(quotation, actor=None)

    with pytest.raises(ValidationError):
        approve_quotation(quotation, actor=user)
    assert not Order.objects.filter(quotation=quotation).exists()


# --- Service layer: cancellation / payment state machine ----------------------------


def test_cancel_order_releases_inventory(customer_with_org):
    _, _, _, _, listing, quotation = _approved_quotation(customer_with_org)
    order = Order.objects.get(quotation=quotation)

    order = cancel_order(order, actor=None, reason="Customer changed mind")
    assert order.status == OrderStatus.CANCELLED
    assert order.cancelled_at is not None

    listing.inventory.refresh_from_db()
    assert listing.inventory.quantity_available_kg == Decimal("1000.000")
    assert listing.inventory.reserved_kg == Decimal("0.000")


def test_cannot_cancel_an_already_cancelled_order(customer_with_org):
    _, _, _, _, _, quotation = _approved_quotation(customer_with_org)
    order = Order.objects.get(quotation=quotation)
    order = cancel_order(order, actor=None, reason="First cancel")

    with pytest.raises(ValidationError):
        cancel_order(order, actor=None, reason="Second cancel")


def test_mark_payment_confirmed_moves_to_processing(customer_with_org):
    _, _, _, _, _, quotation = _approved_quotation(customer_with_org)
    order = Order.objects.get(quotation=quotation)
    assert order.status == OrderStatus.PAYMENT_PENDING

    order = mark_payment_confirmed(order, actor=None)
    assert order.status == OrderStatus.PROCESSING
    assert order.payment_confirmed_at is not None


def test_cannot_confirm_payment_twice(customer_with_org):
    _, _, _, _, _, quotation = _approved_quotation(customer_with_org)
    order = Order.objects.get(quotation=quotation)
    order = mark_payment_confirmed(order, actor=None)

    with pytest.raises(ValidationError):
        mark_payment_confirmed(order, actor=None)


def test_payment_failed_then_retry_returns_to_pending(customer_with_org):
    _, _, _, _, _, quotation = _approved_quotation(customer_with_org)
    order = Order.objects.get(quotation=quotation)

    order = mark_payment_failed(order, actor=None, reason="Card declined")
    assert order.status == OrderStatus.PAYMENT_FAILED

    order = retry_payment(order, actor=None)
    assert order.status == OrderStatus.PAYMENT_PENDING

    order = mark_payment_confirmed(order, actor=None)
    assert order.status == OrderStatus.PROCESSING


def test_cancel_order_from_processing_still_releases_inventory(customer_with_org):
    """D-07: cancellable through every Phase 8 status - Dispatched does not
    exist yet, so there is no point past which cancellation requires more
    than admin/customer action."""
    _, _, _, _, listing, quotation = _approved_quotation(customer_with_org)
    order = Order.objects.get(quotation=quotation)
    order = mark_payment_confirmed(order, actor=None)
    assert order.status == OrderStatus.PROCESSING

    order = cancel_order(order, actor=None, reason="Seller cannot fulfil")
    assert order.status == OrderStatus.CANCELLED
    listing.inventory.refresh_from_db()
    assert listing.inventory.reserved_kg == Decimal("0.000")


# --- API layer -----------------------------------------------------------------


def test_anonymous_cannot_access_orders(client):
    assert client.get(CUSTOMER_URL).status_code == 401
    assert client.get(SELLER_URL).status_code == 401
    assert client.get(ADMIN_URL).status_code == 401


def test_customer_sees_seller_organization_name_but_no_contact_details(
    client, do_login, customer_with_org
):
    user, _org, _seller_user, profile, _listing, quotation = _approved_quotation(customer_with_org)
    order = Order.objects.get(quotation=quotation)

    do_login(client, user)
    r = client.get(f"{CUSTOMER_URL}{order.id}/")
    assert r.status_code == 200
    body = r.json()
    assert body["seller_organization_name"] == profile.organization.name
    assert "phone" not in body
    assert "email" not in body
    assert "seller_public_id" not in body


def test_customer_cannot_view_another_customers_order(client, do_login, customer_with_org):
    _, _, _, _, _, quotation = _approved_quotation(customer_with_org)
    order = Order.objects.get(quotation=quotation)

    other_user = CustomerFactory()
    other_org = OrganizationFactory(org_type=OrganizationType.CUSTOMER)
    add_member(other_org, other_user, MembershipRole.OWNER)
    do_login(client, other_user)
    r = client.get(f"{CUSTOMER_URL}{order.id}/")
    assert r.status_code == 404


def test_seller_sees_customer_organization_name(client, do_login, customer_with_org):
    _, org, seller_user, _profile, _listing, quotation = _approved_quotation(customer_with_org)
    order = Order.objects.get(quotation=quotation)

    do_login(client, seller_user)
    r = client.get(f"{SELLER_URL}{order.id}/")
    assert r.status_code == 200
    body = r.json()
    assert body["customer_organization_name"] == org.name
    assert "phone" not in body
    assert "email" not in body


def test_non_admin_cannot_access_admin_order_endpoints(client, do_login, customer_with_org):
    user, _ = customer_with_org
    do_login(client, user)
    r = client.get(ADMIN_URL)
    assert r.status_code == 403


def test_admin_sees_full_identity_of_both_parties(client, do_login, customer_with_org, admin_user):
    _, org, _seller_user, profile, _listing, quotation = _approved_quotation(customer_with_org)
    order = Order.objects.get(quotation=quotation)

    do_login(client, admin_user)
    r = client.get(f"{ADMIN_URL}{order.id}/")
    assert r.status_code == 200
    body = r.json()
    assert body["customer_organization_name"] == org.name
    assert body["seller_organization_name"] == profile.organization.name
    assert body["customer_public_id"]
    assert body["seller_public_id"]


def test_customer_cancels_own_order(client, do_login, csrf, customer_with_org):
    user, _, _, _, listing, quotation = _approved_quotation(customer_with_org)
    order = Order.objects.get(quotation=quotation)

    do_login(client, user)
    r = client.post(
        f"{CUSTOMER_URL}{order.id}/cancel/",
        {"reason": "No longer needed"},
        format="json",
        **csrf(client),
    )
    assert r.status_code == 200, r.json()
    assert r.json()["status"] == "cancelled"
    listing.inventory.refresh_from_db()
    assert listing.inventory.reserved_kg == Decimal("0.000")


def test_admin_payment_confirm_fail_retry_flow(
    client, do_login, csrf, customer_with_org, admin_user
):
    _, _, _, _, _, quotation = _approved_quotation(customer_with_org)
    order = Order.objects.get(quotation=quotation)

    do_login(client, admin_user)
    r = client.post(
        f"{ADMIN_URL}{order.id}/fail-payment/",
        {"reason": "Card declined"},
        format="json",
        **csrf(client),
    )
    assert r.status_code == 200, r.json()
    assert r.json()["status"] == "payment_failed"

    r = client.post(f"{ADMIN_URL}{order.id}/retry-payment/", **csrf(client))
    assert r.status_code == 200, r.json()
    assert r.json()["status"] == "payment_pending"

    r = client.post(f"{ADMIN_URL}{order.id}/confirm-payment/", **csrf(client))
    assert r.status_code == 200, r.json()
    assert r.json()["status"] == "processing"


def test_admin_cancels_order(client, do_login, csrf, customer_with_org, admin_user):
    _, _, _, _, listing, quotation = _approved_quotation(customer_with_org)
    order = Order.objects.get(quotation=quotation)

    do_login(client, admin_user)
    r = client.post(
        f"{ADMIN_URL}{order.id}/cancel/",
        {"reason": "Fraud check failed"},
        format="json",
        **csrf(client),
    )
    assert r.status_code == 200, r.json()
    assert r.json()["status"] == "cancelled"
    listing.inventory.refresh_from_db()
    assert listing.inventory.reserved_kg == Decimal("0.000")
