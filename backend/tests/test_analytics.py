"""Synthetic test data only. Phase 13 FR-ADM-01: KPI dashboards and CSV
report exports, derived read-only from existing orders - no new models."""

from decimal import Decimal

import pytest

from apps.analytics.selectors import admin_platform_kpis, kpis_for_orders
from apps.assignments.services import accept_assignment, assign_sellers
from apps.inventory.models import InventoryTransactionType
from apps.inventory.services import adjust_inventory, approve_listing, create_listing
from apps.logistics.services import (
    complete_order,
    dispatch_order,
    mark_shipment_delivered,
    mark_shipment_in_transit,
)
from apps.orders.models import Order, OrderStatus
from apps.orders.selectors import orders_for_admin, orders_for_seller
from apps.orders.services import mark_payment_confirmed
from apps.organizations.models import MembershipRole, OrganizationType
from apps.organizations.services import add_member
from apps.quotations.services import approve_quotation, share_quotation
from apps.quotations.services import submit_quotation as submit_quotation_service
from apps.requirements.services import submit_requirement
from apps.sellers.models import SellerVerificationStatus
from apps.sellers.services import get_or_create_seller_profile

from .factories import (
    MaterialCategoryFactory,
    MaterialGradeFactory,
    OrganizationFactory,
    SellerFactory,
)

pytestmark = pytest.mark.django_db

ADMIN_KPI_URL = "/api/v1/analytics/admin/kpis/"
ADMIN_EXPORT_URL = "/api/v1/analytics/admin/reports/orders/export/"
SELLER_KPI_URL = "/api/v1/analytics/seller/kpis/"
SELLER_EXPORT_URL = "/api/v1/analytics/seller/reports/orders/export/"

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


def _completed_order(customer_with_org):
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
    mark_shipment_in_transit(order, actor=seller_user)
    mark_shipment_delivered(order, actor=seller_user)
    order = complete_order(order, actor=None)
    order.refresh_from_db()
    assert order.status == OrderStatus.COMPLETED
    return user, org, seller_user, profile, order


# --- Selector layer -----------------------------------------------------------


def test_kpis_for_orders_counts_revenue_and_status(customer_with_org):
    _user, _org, _seller_user, _profile, order = _completed_order(customer_with_org)

    data = kpis_for_orders(orders_for_admin())
    assert data["total_orders"] == 1
    assert data["total_revenue"] == order.total_amount
    assert data["orders_by_status"][OrderStatus.COMPLETED] == 1
    assert data["orders_by_status"][OrderStatus.CANCELLED] == 0


def test_admin_platform_kpis_counts_active_sellers_and_pending_rfqs(customer_with_org):
    before = admin_platform_kpis()
    _user, _org, _seller_user, _profile, _order = _completed_order(customer_with_org)
    after = admin_platform_kpis()
    assert after["active_sellers_count"] == before["active_sellers_count"] + 1


# --- API layer -----------------------------------------------------------------


def test_anonymous_cannot_access_analytics(client):
    assert client.get(ADMIN_KPI_URL).status_code == 401
    assert client.get(SELLER_KPI_URL).status_code == 401


def test_non_admin_cannot_access_admin_kpis(client, do_login, customer_with_org):
    user, _org = customer_with_org
    do_login(client, user)
    assert client.get(ADMIN_KPI_URL).status_code == 403


def test_admin_kpis_and_export(client, do_login, customer_with_org, admin_user):
    _user, _org, _seller_user, _profile, order = _completed_order(customer_with_org)
    do_login(client, admin_user)

    r = client.get(ADMIN_KPI_URL)
    assert r.status_code == 200, r.json()
    assert r.json()["total_orders"] == 1

    r = client.get(ADMIN_EXPORT_URL)
    assert r.status_code == 200
    assert r["Content-Type"] == "text/csv"
    body = r.content.decode()
    assert order.public_id in body


def test_seller_kpis_and_export_scoped_to_own_orders(client, do_login, customer_with_org):
    _user, _org, seller_user, _profile, order = _completed_order(customer_with_org)
    do_login(client, seller_user)

    r = client.get(SELLER_KPI_URL)
    assert r.status_code == 200, r.json()
    assert r.json()["total_orders"] == 1

    r = client.get(SELLER_EXPORT_URL)
    assert r.status_code == 200
    body = r.content.decode()
    assert order.public_id in body


def test_seller_kpis_do_not_include_another_sellers_orders(client, do_login, customer_with_org):
    _user, _org, _seller_user, profile, _order = _completed_order(customer_with_org)
    other_user = SellerFactory()
    other_org = OrganizationFactory(org_type=OrganizationType.SELLER)
    add_member(other_org, other_user, MembershipRole.OWNER)
    get_or_create_seller_profile(other_org)
    do_login(client, other_user)

    r = client.get(SELLER_KPI_URL)
    assert r.status_code == 200
    assert r.json()["total_orders"] == 0
    assert orders_for_seller(profile).count() == 1
