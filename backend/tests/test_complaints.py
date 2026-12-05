"""Synthetic test data only. Phase 12 (complaints half, D-14): customer- or
seller-raised complaints/disputes, admin-mediated resolution only - no
automated refund/payout action exists or is triggered (matches the existing
scope boundary: manual settlement only). Raisable only once the order has
reached ``delivered`` or ``completed`` (D-14)."""

from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError

from apps.assignments.services import accept_assignment, assign_sellers
from apps.complaints.models import ComplaintStatus
from apps.complaints.services import (
    mark_in_review,
    raise_customer_complaint,
    raise_seller_complaint,
    reject_complaint,
    resolve_complaint,
)
from apps.inventory.models import InventoryTransactionType
from apps.inventory.services import adjust_inventory, approve_listing, create_listing
from apps.logistics.services import dispatch_order
from apps.orders.models import Order, OrderStatus
from apps.orders.services import mark_payment_confirmed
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

CUSTOMER_LIST_URL = "/api/v1/complaints/mine/"
CUSTOMER_RAISE_URL = "/api/v1/complaints/mine/orders/"
SELLER_LIST_URL = "/api/v1/complaints/seller/"
SELLER_RAISE_URL = "/api/v1/complaints/seller/orders/"
ADMIN_URL = "/api/v1/complaints/admin/"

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


def _dispatched_order(customer_with_org):
    user, org = customer_with_org
    category = MaterialCategoryFactory()
    grade = MaterialGradeFactory(category=category)
    requirement = submit_requirement(
        org,
        created_by=user,
        data={"category": category, "grade": grade, "quantity_kg": QUOTE_DATA["quantity_kg"]},
    )
    seller_user, profile, listing = _seller_with_listing(grade)
    (assignment,) = assign_sellers(requirement, [profile], actor=None)
    accept_assignment(assignment, actor=None)
    quotation = submit_quotation_service(
        assignment, data=dict(QUOTE_DATA, listing=listing), actor=seller_user
    )
    quotation = share_quotation(quotation, actor=None)
    quotation = approve_quotation(quotation, actor=user)
    order = Order.objects.get(quotation=quotation)
    order = mark_payment_confirmed(order, actor=None)
    dispatch_order(order, actor=seller_user)
    order.refresh_from_db()
    return user, org, seller_user, profile, order


def _delivered_order(customer_with_org):
    user, org, seller_user, profile, order = _dispatched_order(customer_with_org)
    from apps.logistics.services import mark_shipment_delivered, mark_shipment_in_transit

    mark_shipment_in_transit(order, actor=seller_user)
    mark_shipment_delivered(order, actor=seller_user)
    order.refresh_from_db()
    assert order.status == OrderStatus.DELIVERED
    return user, org, seller_user, profile, order


# --- Service layer -----------------------------------------------------------


def test_customer_can_raise_complaint_on_delivered_order(customer_with_org):
    user, _org, _seller_user, _profile, order = _delivered_order(customer_with_org)
    complaint = raise_customer_complaint(order, actor=user, description="Wrong grade received")
    assert complaint.status == ComplaintStatus.OPEN
    assert complaint.public_id.startswith("CMP-")


def test_seller_can_raise_complaint_on_delivered_order(customer_with_org):
    _user, _org, seller_user, _profile, order = _delivered_order(customer_with_org)
    complaint = raise_seller_complaint(order, actor=seller_user, description="Payment dispute")
    assert complaint.raised_by_role == "seller"


def test_cannot_raise_complaint_before_delivered(customer_with_org):
    user, _org, _seller_user, _profile, order = _dispatched_order(customer_with_org)
    with pytest.raises(ValidationError):
        raise_customer_complaint(order, actor=user, description="Too early")


def test_admin_resolution_lifecycle(customer_with_org):
    user, _org, _seller_user, _profile, order = _delivered_order(customer_with_org)
    complaint = raise_customer_complaint(order, actor=user, description="Wrong grade")

    complaint = mark_in_review(complaint, actor=None)
    assert complaint.status == ComplaintStatus.IN_REVIEW

    complaint = resolve_complaint(complaint, actor=None, resolution_note="Replacement arranged")
    assert complaint.status == ComplaintStatus.RESOLVED
    assert complaint.resolved_at is not None


def test_cannot_resolve_an_already_resolved_complaint(customer_with_org):
    user, _org, _seller_user, _profile, order = _delivered_order(customer_with_org)
    complaint = raise_customer_complaint(order, actor=user, description="Wrong grade")
    complaint = resolve_complaint(complaint, actor=None, resolution_note="Fixed")

    with pytest.raises(ValidationError):
        resolve_complaint(complaint, actor=None, resolution_note="Again")


def test_reject_complaint(customer_with_org):
    user, _org, _seller_user, _profile, order = _delivered_order(customer_with_org)
    complaint = raise_customer_complaint(order, actor=user, description="Minor delay")
    complaint = reject_complaint(complaint, actor=None, resolution_note="Within SLA")
    assert complaint.status == ComplaintStatus.REJECTED


# --- API layer ---------------------------------------------------------------


def test_anonymous_cannot_access_complaints(client):
    assert client.get(ADMIN_URL).status_code == 401


def test_customer_raises_and_lists_own_complaint(client, do_login, csrf, customer_with_org):
    user, _org, _seller_user, _profile, order = _delivered_order(customer_with_org)
    do_login(client, user)

    r = client.post(
        f"{CUSTOMER_RAISE_URL}{order.id}/raise/",
        {"description": "Wrong grade received"},
        format="json",
        **csrf(client),
    )
    assert r.status_code == 201, r.json()
    assert r.json()["status"] == "open"

    r = client.get(CUSTOMER_LIST_URL)
    assert r.status_code == 200
    assert r.json()["results"][0]["description"] == "Wrong grade received"


def test_seller_raises_and_lists_own_complaint(client, do_login, csrf, customer_with_org):
    _user, _org, seller_user, _profile, order = _delivered_order(customer_with_org)
    do_login(client, seller_user)

    r = client.post(
        f"{SELLER_RAISE_URL}{order.id}/raise/",
        {"description": "Payment delay"},
        format="json",
        **csrf(client),
    )
    assert r.status_code == 201, r.json()

    r = client.get(SELLER_LIST_URL)
    assert r.status_code == 200
    assert r.json()["results"][0]["raised_by_role"] == "seller"


def test_cannot_raise_complaint_before_delivered_via_api(client, do_login, csrf, customer_with_org):
    user, _org, _seller_user, _profile, order = _dispatched_order(customer_with_org)
    do_login(client, user)

    r = client.post(
        f"{CUSTOMER_RAISE_URL}{order.id}/raise/",
        {"description": "Too early"},
        format="json",
        **csrf(client),
    )
    assert r.status_code == 400


def test_customer_cannot_raise_complaint_on_another_customers_order(
    client, do_login, csrf, customer_with_org
):
    _user, _org, _seller_user, _profile, order = _delivered_order(customer_with_org)

    other = CustomerFactory()
    other_org = OrganizationFactory(org_type=OrganizationType.CUSTOMER)
    add_member(other_org, other, MembershipRole.OWNER)
    do_login(client, other)

    r = client.post(
        f"{CUSTOMER_RAISE_URL}{order.id}/raise/",
        {"description": "Not mine"},
        format="json",
        **csrf(client),
    )
    assert r.status_code == 404


def test_admin_sees_both_sides_and_resolves(client, do_login, csrf, customer_with_org, admin_user):
    user, _org, _seller_user, _profile, order = _delivered_order(customer_with_org)
    do_login(client, user)
    client.post(
        f"{CUSTOMER_RAISE_URL}{order.id}/raise/",
        {"description": "Wrong grade received"},
        format="json",
        **csrf(client),
    )

    do_login(client, admin_user)
    r = client.get(ADMIN_URL)
    assert r.status_code == 200
    complaint_id = r.json()["results"][0]["id"]
    assert r.json()["results"][0]["customer_organization_name"]

    r = client.post(f"{ADMIN_URL}{complaint_id}/mark-in-review/", **csrf(client))
    assert r.status_code == 200, r.json()

    r = client.post(
        f"{ADMIN_URL}{complaint_id}/resolve/",
        {"resolution_note": "Replacement dispatched"},
        format="json",
        **csrf(client),
    )
    assert r.status_code == 200, r.json()
    assert r.json()["status"] == "resolved"


def test_non_admin_cannot_access_admin_complaint_endpoints(client, do_login, customer_with_org):
    user, _ = customer_with_org
    do_login(client, user)
    assert client.get(ADMIN_URL).status_code == 403


def test_description_cannot_be_blank(client, do_login, csrf, customer_with_org):
    user, _org, _seller_user, _profile, order = _delivered_order(customer_with_org)
    do_login(client, user)

    r = client.post(
        f"{CUSTOMER_RAISE_URL}{order.id}/raise/", {"description": ""}, format="json", **csrf(client)
    )
    assert r.status_code == 400
