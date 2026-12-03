"""Synthetic test data only. Phase 10: dispatch and delivery - Shipment/
DeliveryRecord tracking (FR-LOG-01), the Order state machine's
processing -> dispatched -> in_transit -> delivered -> completed path,
delivery-failure -> redispatch, and D-07 (dispatched orders are no longer
cancellable). No courier/ERP integration and no delivery address exist
(D-05's legal delivery-exception list is still open) - only status/
carrier-name/tracking-reference are tracked."""

from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError

from apps.assignments.services import accept_assignment, assign_sellers
from apps.inventory.models import InventoryTransactionType
from apps.inventory.services import adjust_inventory, approve_listing, create_listing
from apps.logistics.models import Shipment, ShipmentStatus
from apps.logistics.services import (
    complete_order,
    dispatch_order,
    mark_shipment_delivered,
    mark_shipment_delivery_failed,
    mark_shipment_in_transit,
    redispatch_order,
)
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

CUSTOMER_URL = "/api/v1/logistics/mine/orders/"
SELLER_URL = "/api/v1/logistics/seller/orders/"
ADMIN_URL = "/api/v1/logistics/admin/"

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


def _processing_order(customer_with_org):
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
    assert order.status == OrderStatus.PROCESSING
    return user, org, seller_user, profile, order


# --- Service layer: dispatch, tracking, delivery failure/redispatch, completion ----


def test_dispatch_order_creates_shipment_and_moves_order(customer_with_org):
    _user, _org, seller_user, _profile, order = _processing_order(customer_with_org)

    shipment = dispatch_order(
        order, carrier_name="BlueDart", tracking_reference="BD123", actor=seller_user
    )
    assert shipment.status == ShipmentStatus.DISPATCHED
    assert shipment.carrier_name == "BlueDart"
    order.refresh_from_db()
    assert order.status == OrderStatus.DISPATCHED
    assert order.is_cancellable is False


def test_dispatch_order_rejected_unless_processing(customer_with_org):
    _user, _org, seller_user, _profile, order = _processing_order(customer_with_org)
    dispatch_order(order, actor=seller_user)

    with pytest.raises(ValidationError):
        dispatch_order(order, actor=seller_user)


def test_full_happy_path_to_completion(customer_with_org):
    user, _org, seller_user, _profile, order = _processing_order(customer_with_org)

    dispatch_order(order, carrier_name="BlueDart", tracking_reference="BD123", actor=seller_user)
    mark_shipment_in_transit(order, actor=seller_user, note="Left warehouse")
    order.refresh_from_db()
    assert order.status == OrderStatus.IN_TRANSIT

    mark_shipment_delivered(order, actor=seller_user, note="Handed to customer")
    order.refresh_from_db()
    assert order.status == OrderStatus.DELIVERED

    shipment = Shipment.objects.get(order=order)
    assert shipment.delivered_at is not None
    assert shipment.delivery_records.count() == 3

    order = complete_order(order, actor=user)
    assert order.status == OrderStatus.COMPLETED


def test_delivery_failure_and_redispatch_creates_new_shipment(customer_with_org):
    _user, _org, seller_user, _profile, order = _processing_order(customer_with_org)

    dispatch_order(order, actor=seller_user)
    mark_shipment_delivery_failed(order, actor=seller_user, reason="Address unreachable")
    order.refresh_from_db()
    assert order.status == OrderStatus.DELIVERY_FAILED
    assert Shipment.objects.filter(order=order).count() == 1

    new_shipment = redispatch_order(
        order, carrier_name="Delhivery", tracking_reference="DL999", actor=seller_user
    )
    order.refresh_from_db()
    assert order.status == OrderStatus.DISPATCHED
    assert Shipment.objects.filter(order=order).count() == 2
    assert new_shipment.carrier_name == "Delhivery"

    first_shipment = Shipment.objects.exclude(id=new_shipment.id).get(order=order)
    assert first_shipment.status == ShipmentStatus.DELIVERY_FAILED
    assert first_shipment.failure_reason == "Address unreachable"


def test_complete_order_rejected_unless_delivered(customer_with_org):
    user, _org, _seller_user, _profile, order = _processing_order(customer_with_org)

    with pytest.raises(ValidationError):
        complete_order(order, actor=user)


# --- API layer -----------------------------------------------------------------


def test_anonymous_cannot_access_logistics(client):
    assert client.get(ADMIN_URL).status_code == 401


def test_seller_dispatches_own_order_then_customer_tracks_and_confirms_receipt(
    client, do_login, csrf, customer_with_org
):
    user, _org, seller_user, _profile, order = _processing_order(customer_with_org)

    do_login(client, seller_user)
    r = client.post(
        f"{SELLER_URL}{order.id}/dispatch/",
        {"carrier_name": "BlueDart", "tracking_reference": "BD123"},
        format="json",
        **csrf(client),
    )
    assert r.status_code == 201, r.json()
    assert r.json()["carrier_name"] == "BlueDart"

    r = client.post(f"{SELLER_URL}{order.id}/mark-in-transit/", **csrf(client))
    assert r.status_code == 200, r.json()
    r = client.post(f"{SELLER_URL}{order.id}/mark-delivered/", **csrf(client))
    assert r.status_code == 200, r.json()

    do_login(client, user)
    r = client.get(f"{CUSTOMER_URL}{order.id}/shipments/")
    assert r.status_code == 200
    assert r.json()[0]["status"] == "delivered"
    assert "carrier_name" in r.json()[0]

    r = client.post(f"{CUSTOMER_URL}{order.id}/confirm-receipt/", **csrf(client))
    assert r.status_code == 200, r.json()
    assert r.json()["status"] == "completed"


def test_seller_cannot_dispatch_another_sellers_order(client, do_login, csrf, customer_with_org):
    _, _org, _seller_user, _profile, order = _processing_order(customer_with_org)

    other_seller = SellerFactory()
    other_org = OrganizationFactory(org_type=OrganizationType.SELLER)
    add_member(other_org, other_seller, MembershipRole.OWNER)
    do_login(client, other_seller)

    r = client.post(f"{SELLER_URL}{order.id}/dispatch/", **csrf(client))
    assert r.status_code == 404


def test_customer_cannot_see_another_customers_shipments(client, do_login, csrf, customer_with_org):
    _, _org, seller_user, _profile, order = _processing_order(customer_with_org)
    do_login(client, seller_user)
    client.post(f"{SELLER_URL}{order.id}/dispatch/", **csrf(client))

    other_user = CustomerFactory()
    other_org = OrganizationFactory(org_type=OrganizationType.CUSTOMER)
    add_member(other_org, other_user, MembershipRole.OWNER)
    do_login(client, other_user)

    r = client.get(f"{CUSTOMER_URL}{order.id}/shipments/")
    assert r.status_code == 404


def test_non_admin_cannot_access_admin_logistics_endpoints(client, do_login, customer_with_org):
    user, _ = customer_with_org
    do_login(client, user)
    assert client.get(ADMIN_URL).status_code == 403


def test_admin_can_monitor_and_override_any_order(
    client, do_login, csrf, customer_with_org, admin_user
):
    _, _org, seller_user, _profile, order = _processing_order(customer_with_org)
    do_login(client, seller_user)
    client.post(f"{SELLER_URL}{order.id}/dispatch/", **csrf(client))

    do_login(client, admin_user)
    r = client.get(ADMIN_URL)
    assert r.status_code == 200
    assert r.json()["results"][0]["order_public_id"] == order.public_id

    r = client.get(f"{ADMIN_URL}orders/{order.id}/shipments/")
    assert r.status_code == 200
    assert r.json()[0]["customer_organization_name"]

    r = client.post(f"{ADMIN_URL}orders/{order.id}/mark-in-transit/", **csrf(client))
    assert r.status_code == 200, r.json()

    r = client.post(
        f"{ADMIN_URL}orders/{order.id}/mark-delivery-failed/",
        {"reason": "Customer unavailable"},
        format="json",
        **csrf(client),
    )
    assert r.status_code == 200, r.json()

    r = client.post(f"{ADMIN_URL}orders/{order.id}/redispatch/", **csrf(client))
    assert r.status_code == 201, r.json()

    r = client.post(f"{ADMIN_URL}orders/{order.id}/mark-in-transit/", **csrf(client))
    assert r.status_code == 200, r.json()

    r = client.post(f"{ADMIN_URL}orders/{order.id}/mark-delivered/", **csrf(client))
    assert r.status_code == 200, r.json()

    r = client.post(f"{ADMIN_URL}orders/{order.id}/complete/", **csrf(client))
    assert r.status_code == 200, r.json()
    assert r.json()["status"] == "completed"


def test_seller_marks_delivery_failed_and_redispatches_via_api(
    client, do_login, csrf, customer_with_org
):
    _, _org, seller_user, _profile, order = _processing_order(customer_with_org)
    do_login(client, seller_user)
    client.post(f"{SELLER_URL}{order.id}/dispatch/", **csrf(client))

    r = client.post(
        f"{SELLER_URL}{order.id}/mark-delivery-failed/",
        {"reason": "No one home"},
        format="json",
        **csrf(client),
    )
    assert r.status_code == 200, r.json()
    assert r.json()["status"] == "delivery_failed"
    assert r.json()["failure_reason"] == "No one home"

    r = client.post(
        f"{SELLER_URL}{order.id}/redispatch/",
        {"carrier_name": "Delhivery"},
        format="json",
        **csrf(client),
    )
    assert r.status_code == 201, r.json()
    assert r.json()["carrier_name"] == "Delhivery"


def test_mark_delivery_failed_requires_a_reason(client, do_login, csrf, customer_with_org):
    _, _org, seller_user, _profile, order = _processing_order(customer_with_org)
    do_login(client, seller_user)
    client.post(f"{SELLER_URL}{order.id}/dispatch/", **csrf(client))

    r = client.post(
        f"{SELLER_URL}{order.id}/mark-delivery-failed/",
        {"reason": ""},
        format="json",
        **csrf(client),
    )
    assert r.status_code == 400


def test_admin_can_dispatch_an_order_directly(
    client, do_login, csrf, customer_with_org, admin_user
):
    _, _org, _seller_user, _profile, order = _processing_order(customer_with_org)

    do_login(client, admin_user)
    r = client.post(
        f"{ADMIN_URL}orders/{order.id}/dispatch/",
        {"carrier_name": "Admin Override Logistics"},
        format="json",
        **csrf(client),
    )
    assert r.status_code == 201, r.json()
    assert r.json()["carrier_name"] == "Admin Override Logistics"


def test_dispatched_order_is_no_longer_cancellable(client, do_login, csrf, customer_with_org):
    user, _org, seller_user, _profile, order = _processing_order(customer_with_org)
    do_login(client, seller_user)
    client.post(f"{SELLER_URL}{order.id}/dispatch/", **csrf(client))

    do_login(client, user)
    r = client.post(
        f"/api/v1/orders/mine/{order.id}/cancel/",
        {"reason": "Changed my mind"},
        format="json",
        **csrf(client),
    )
    assert r.status_code == 400
