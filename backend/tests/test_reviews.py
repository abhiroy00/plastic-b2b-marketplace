"""Synthetic test data only. Phase 12 (reviews half, D-14): verified order
reviews only - a review may be created only once an order reaches
``completed`` (D-14: "verified only"), is auto-published the moment it's
created (no admin pre-approval), and Super Admin may hide (never delete) an
inappropriate one afterwards."""

from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError

from apps.assignments.services import accept_assignment, assign_sellers
from apps.inventory.models import InventoryTransactionType
from apps.inventory.services import adjust_inventory, approve_listing, create_listing
from apps.logistics.services import complete_order, dispatch_order, mark_shipment_delivered
from apps.orders.models import Order, OrderStatus
from apps.orders.services import mark_payment_confirmed
from apps.organizations.models import MembershipRole, OrganizationType
from apps.organizations.services import add_member
from apps.quotations.services import approve_quotation, share_quotation
from apps.quotations.services import submit_quotation as submit_quotation_service
from apps.requirements.services import submit_requirement
from apps.reviews.services import create_review, hide_review, unhide_review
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

CUSTOMER_URL = "/api/v1/reviews/mine/orders/"
SELLER_URL = "/api/v1/reviews/seller/"
ADMIN_URL = "/api/v1/reviews/admin/"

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
    from apps.logistics.services import mark_shipment_in_transit

    mark_shipment_in_transit(order, actor=seller_user)
    mark_shipment_delivered(order, actor=seller_user)
    order = complete_order(order, actor=user)
    assert order.status == OrderStatus.COMPLETED
    return user, org, seller_user, profile, order


# --- Service layer -----------------------------------------------------------


def test_create_review_on_completed_order(customer_with_org):
    user, _org, _seller_user, _profile, order = _completed_order(customer_with_org)
    review = create_review(order, actor=user, rating=5, comment="Great seller")
    assert review.rating == 5
    assert review.is_hidden is False


def test_cannot_review_an_order_twice(customer_with_org):
    user, _org, _seller_user, _profile, order = _completed_order(customer_with_org)
    create_review(order, actor=user, rating=5)
    with pytest.raises(ValidationError):
        create_review(order, actor=user, rating=4)


def test_cannot_review_before_completed(customer_with_org):
    user, org = customer_with_org
    category = MaterialCategoryFactory()
    grade = MaterialGradeFactory(category=category)
    requirement = submit_requirement(
        org, created_by=user, data={"category": category, "grade": grade, "quantity_kg": 500}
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

    with pytest.raises(ValidationError):
        create_review(order, actor=user, rating=5)


def test_hidden_review_is_excluded_from_seller_visible_queryset(customer_with_org):
    user, _org, _seller_user, profile, order = _completed_order(customer_with_org)
    review = create_review(order, actor=user, rating=1, comment="Bad")
    from apps.reviews.selectors import reviews_for_seller

    assert reviews_for_seller(profile).count() == 1
    hide_review(review, actor=None, reason="Abusive language")
    assert reviews_for_seller(profile).count() == 0
    unhide_review(review, actor=None)
    assert reviews_for_seller(profile).count() == 1


# --- API layer ---------------------------------------------------------------


def test_anonymous_cannot_access_reviews(client):
    assert client.get(ADMIN_URL).status_code == 401


def test_customer_can_create_and_view_own_review(client, do_login, csrf, customer_with_org):
    user, _org, _seller_user, _profile, order = _completed_order(customer_with_org)
    do_login(client, user)

    r = client.post(
        f"{CUSTOMER_URL}{order.id}/",
        {"rating": 5, "comment": "Fast delivery"},
        format="json",
        **csrf(client),
    )
    assert r.status_code == 201, r.json()

    r = client.get(f"{CUSTOMER_URL}{order.id}/")
    assert r.status_code == 200
    assert r.json()["rating"] == 5


def test_rating_out_of_range_is_rejected(client, do_login, csrf, customer_with_org):
    user, _org, _seller_user, _profile, order = _completed_order(customer_with_org)
    do_login(client, user)

    r = client.post(f"{CUSTOMER_URL}{order.id}/", {"rating": 6}, format="json", **csrf(client))
    assert r.status_code == 400


def test_customer_cannot_review_another_customers_order(client, do_login, csrf, customer_with_org):
    _user, _org, _seller_user, _profile, order = _completed_order(customer_with_org)

    other = CustomerFactory()
    other_org = OrganizationFactory(org_type=OrganizationType.CUSTOMER)
    add_member(other_org, other, MembershipRole.OWNER)
    do_login(client, other)

    r = client.post(f"{CUSTOMER_URL}{order.id}/", {"rating": 5}, format="json", **csrf(client))
    assert r.status_code == 404


def test_seller_sees_visible_review_on_their_order(client, do_login, csrf, customer_with_org):
    user, _org, seller_user, _profile, order = _completed_order(customer_with_org)
    do_login(client, user)
    client.post(f"{CUSTOMER_URL}{order.id}/", {"rating": 4}, format="json", **csrf(client))

    do_login(client, seller_user)
    r = client.get(SELLER_URL)
    assert r.status_code == 200
    assert r.json()["results"][0]["rating"] == 4
    assert "customer_organization_name" not in r.json()["results"][0]


def test_admin_can_hide_and_unhide_a_review(client, do_login, csrf, customer_with_org, admin_user):
    user, _org, _seller_user, _profile, order = _completed_order(customer_with_org)
    do_login(client, user)
    r = client.post(f"{CUSTOMER_URL}{order.id}/", {"rating": 1}, format="json", **csrf(client))
    review_id = r.json()["id"]

    do_login(client, admin_user)
    r = client.get(ADMIN_URL)
    assert r.status_code == 200
    assert r.json()["results"][0]["customer_organization_name"]

    r = client.post(
        f"{ADMIN_URL}{review_id}/hide/",
        {"reason": "Abusive language"},
        format="json",
        **csrf(client),
    )
    assert r.status_code == 200, r.json()
    assert r.json()["is_hidden"] is True

    r = client.post(f"{ADMIN_URL}{review_id}/unhide/", **csrf(client))
    assert r.status_code == 200
    assert r.json()["is_hidden"] is False


def test_non_admin_cannot_access_admin_review_endpoints(client, do_login, customer_with_org):
    user, _ = customer_with_org
    do_login(client, user)
    assert client.get(ADMIN_URL).status_code == 403
