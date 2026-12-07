"""Synthetic test data only. Public storefront API (D-13 revised 2026-12-05): anonymous
visitors may browse categories, grades, offers, reviews and top sellers. These tests pin
down what is public, what never is (privacy allow-list), and that non-public offers
(pending/rejected/inactive listings, unapproved/suspended sellers) never appear."""

import json
from decimal import Decimal

import pytest

from apps.assignments.models import RequirementAssignment
from apps.catalog.models import AttributeDataType
from apps.catalog.services import set_specification
from apps.inventory.models import InventoryTransactionType
from apps.inventory.services import adjust_inventory, approve_listing, create_listing
from apps.organizations.models import MembershipRole, OrganizationType
from apps.organizations.services import add_member, upsert_profile
from apps.requirements.models import Requirement, RequirementBookingMode
from apps.reviews.services import create_review, hide_review
from apps.sellers.models import SellerVerificationStatus
from apps.sellers.services import get_or_create_seller_profile

from .factories import (
    MaterialAttributeFactory,
    MaterialCategoryFactory,
    MaterialGradeFactory,
    OrganizationFactory,
    SellerFactory,
)
from .test_reviews import _completed_order

pytestmark = pytest.mark.django_db

BASE = "/api/v1/storefront"

FORBIDDEN_KEYS = {
    "email",
    "phone",
    "contact_email",
    "contact_phone",
    "gst_number",
    "pan_number",
    "organization",
    "organization_id",
    "organization_name",
    "seller_organization_name",
    "seller_profile",
    "seller_profile_id",
    "customer_organization",
    "quantity_available_kg",
    "registered_address_line1",
    "bank",
    "documents",
}


def _seller(*, city="Ahmedabad", state="Gujarat", status=SellerVerificationStatus.APPROVED):
    user = SellerFactory()
    org = OrganizationFactory(org_type=OrganizationType.SELLER, name="Secret Polymers Pvt Ltd")
    add_member(org, user, MembershipRole.OWNER)
    upsert_profile(
        org,
        {
            "registered_city": city,
            "registered_state": state,
            "contact_phone": "+919999999999",
            "contact_email": "secret-seller@example.test",
            "gst_number": "24ABCDE1234F1Z5",
            "registered_address_line1": "Plot 42, Secret Estate",
        },
    )
    profile = get_or_create_seller_profile(org)
    profile.status = status
    profile.save(update_fields=["status"])
    return user, profile


def _set_status(profile, status):
    profile.status = status
    profile.save(update_fields=["status"])


def _offer(profile, grade, *, price="100", moq="1000", stock="50000", approve=True):
    listing = create_listing(
        profile,
        {"grade": grade, "price_per_kg": Decimal(price), "moq_kg": Decimal(moq)},
    )
    if approve:
        approve_listing(listing, actor=None)
    if Decimal(stock):
        adjust_inventory(
            listing,
            change_kg=Decimal(stock),
            transaction_type=InventoryTransactionType.RESTOCK,
            note="Initial stock",
            actor=None,
        )
    return listing


def _keys(data) -> set[str]:
    found: set[str] = set()
    if isinstance(data, dict):
        for key, value in data.items():
            found.add(key)
            found |= _keys(value)
    elif isinstance(data, list):
        for item in data:
            found |= _keys(item)
    return found


def _assert_private(response) -> None:
    body = json.dumps(response.json())
    assert not (_keys(response.json()) & FORBIDDEN_KEYS), _keys(response.json()) & FORBIDDEN_KEYS
    for secret in (
        "Secret Polymers",
        "secret-seller@example.test",
        "+919999999999",
        "24ABCDE1234F1Z5",
        "Secret Estate",
    ):
        assert secret not in body


@pytest.fixture
def market():
    category = MaterialCategoryFactory(name="Polypropylene")
    grade = MaterialGradeFactory(category=category, name="PP Raffia")
    other = MaterialGradeFactory(category=category, name="PP Injection")
    _u1, gujarat = _seller()
    _u2, delhi = _seller(city="Narela", state="Delhi")
    _offer(gujarat, grade, price="96")
    _offer(delhi, grade, price="104", stock="1500")  # below 10 x MOQ: limited
    _offer(gujarat, other, price="99", stock="0")
    return {"category": category, "grade": grade, "other": other, "gujarat": gujarat}


# --- Access --------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "path",
    ["/categories/", "/grades/", "/sellers/top/"],
)
def test_anonymous_visitor_can_browse(client, market, path):
    response = client.get(BASE + path)
    assert response.status_code == 200


def test_public_endpoints_ignore_a_stale_session_cookie(client, market):
    client.cookies["pcm_access"] = "not-a-valid-token"
    assert client.get(f"{BASE}/grades/").status_code == 200


def test_public_endpoints_are_read_only(client, market, csrf):
    headers = csrf(client)
    assert client.post(f"{BASE}/grades/", {}, **headers).status_code == 405
    grade = market["grade"]
    assert client.delete(f"{BASE}/grades/{grade.id}/", **headers).status_code == 405


def test_unknown_grade_returns_404(client, db):
    response = client.get(f"{BASE}/grades/00000000-0000-0000-0000-000000000000/")
    assert response.status_code == 404


def test_inactive_grade_and_category_are_hidden(client, market):
    market["other"].is_active = False
    market["other"].save(update_fields=["is_active"])
    names = [g["name"] for g in client.get(f"{BASE}/grades/").json()["results"]]
    assert names == ["PP Raffia"]
    assert client.get(f"{BASE}/grades/{market['other'].id}/").status_code == 404

    market["category"].is_active = False
    market["category"].save(update_fields=["is_active"])
    assert client.get(f"{BASE}/categories/").json()["count"] == 0
    assert client.get(f"{BASE}/grades/").json()["count"] == 0


# --- Aggregates and filters --------------------------------------------------------------


def test_grade_aggregates_only_count_public_offers(client, market):
    grade = market["grade"]
    _u, pending_seller = _seller()
    _offer(pending_seller, grade, price="10")
    _set_status(pending_seller, SellerVerificationStatus.UNDER_REVIEW)
    _u, suspended = _seller()
    _offer(suspended, grade, price="11")
    _set_status(suspended, SellerVerificationStatus.SUSPENDED)
    _u, approved = _seller()
    _offer(approved, grade, price="12", approve=False)  # pending listing approval

    data = client.get(f"{BASE}/grades/{grade.id}/").json()
    assert data["seller_count"] == 2
    assert data["min_price"] == "96.00"
    assert data["max_price"] == "104.00"
    assert data["in_stock"] is True

    offers = client.get(f"{BASE}/grades/{grade.id}/offers/").json()["results"]
    assert sorted(o["price_per_kg"] for o in offers) == ["104.00", "96.00"]


def test_offer_shows_stock_status_not_quantity(client, market):
    offers = client.get(f"{BASE}/grades/{market['grade'].id}/offers/?ordering=price").json()
    statuses = [o["stock_status"] for o in offers["results"]]
    assert statuses == ["in_stock", "limited"]
    other = client.get(f"{BASE}/grades/{market['other'].id}/offers/").json()["results"]
    assert other[0]["stock_status"] == "out_of_stock"


def test_offer_identifies_seller_by_public_id_and_location_only(client, market):
    offers = client.get(f"{BASE}/grades/{market['grade'].id}/offers/?ordering=price").json()
    first = offers["results"][0]
    assert first["seller_public_id"].startswith("SL")
    assert (first["seller_city"], first["seller_state"]) == ("Ahmedabad", "Gujarat")
    assert first["kyc_verified"] is True


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("q=raffia", ["PP Raffia"]),
        ("in_stock=1", ["PP Raffia"]),
        ("state=delhi", ["PP Raffia"]),
        ("max_price=97", ["PP Raffia"]),
        ("min_price=100", ["PP Raffia"]),
        ("listed=1&q=nothing-matches", []),
        ("min_price=not-a-number", ["PP Injection", "PP Raffia"]),
    ],
)
def test_grade_filters(client, market, query, expected):
    data = client.get(f"{BASE}/grades/?{query}").json()
    assert sorted(g["name"] for g in data["results"]) == expected


def test_category_filter_and_price_ordering(client, market):
    MaterialGradeFactory(category=MaterialCategoryFactory(name="PVC"), name="PVC K67")
    slug = market["category"].slug
    data = client.get(f"{BASE}/grades/?category={slug}&ordering=price_asc").json()
    assert [g["name"] for g in data["results"]] == ["PP Raffia", "PP Injection"]


def test_numeric_and_text_specification_filters(client, market):
    mfi = MaterialAttributeFactory(name="MFI", data_type=AttributeDataType.NUMBER)
    application = MaterialAttributeFactory(name="Application", data_type=AttributeDataType.TEXT)
    set_specification(market["grade"], mfi, "3.5")
    set_specification(market["other"], mfi, "11")
    set_specification(market["grade"], application, "Raffia")
    set_specification(market["other"], application, "Injection")

    in_range = client.get(f"{BASE}/grades/?num_attr={mfi.id}&num_min=10&num_max=12").json()
    assert [g["name"] for g in in_range["results"]] == ["PP Injection"]
    by_text = client.get(f"{BASE}/grades/?text_attr={application.id}&text_value=Raffia").json()
    assert [g["name"] for g in by_text["results"]] == ["PP Raffia"]

    facets = client.get(f"{BASE}/categories/{market['category'].slug}/facets/").json()
    assert facets["numeric_attributes"][0]["name"] == "MFI"
    assert facets["numeric_attributes"][0]["min"] == "3.5000"
    assert {s["state"] for s in facets["states"]} == {"Delhi", "Gujarat"}
    assert facets["price_min"] == "96.00"


def test_category_list_counts(client, market):
    data = client.get(f"{BASE}/categories/").json()["results"][0]
    assert (data["grade_count"], data["seller_count"], data["min_price"]) == (2, 2, "96.00")
    detail = client.get(f"{BASE}/categories/{market['category'].slug}/")
    assert detail.status_code == 200


# --- Privacy ------------------------------------------------------------------------------


def test_no_endpoint_leaks_private_seller_or_customer_data(client, market, customer_with_org):
    _user, _org, _seller_user, _profile, order = _completed_order(customer_with_org)
    create_review(order, actor=customer_with_org[0], rating=5, comment="Great")
    grade = market["grade"]
    for path in (
        "/categories/",
        "/grades/",
        f"/grades/{grade.id}/",
        f"/grades/{grade.id}/offers/",
        f"/grades/{order.listing.grade_id}/reviews/",
        f"/grades/{order.listing.grade_id}/rating-summary/",
        "/sellers/top/",
        f"/categories/{market['category'].slug}/facets/",
    ):
        response = client.get(BASE + path)
        assert response.status_code == 200, path
        _assert_private(response)


def test_reviews_are_public_but_hidden_reviews_are_not(client, customer_with_org, admin_user):
    user, _org, _seller_user, _profile, order = _completed_order(customer_with_org)
    review = create_review(order, actor=user, rating=4, comment="Bags slightly damaged")
    url = f"{BASE}/grades/{order.listing.grade_id}/reviews/"

    data = client.get(url).json()["results"]
    assert data[0]["comment"] == "Bags slightly damaged"
    assert data[0]["order_public_id"] == order.public_id
    assert data[0]["customer_public_id"] == user.public_id
    summary = client.get(f"{BASE}/grades/{order.listing.grade_id}/rating-summary/").json()
    assert summary["review_count"] == 1
    assert summary["distribution"]["4"] == 1

    hide_review(review, actor=admin_user, reason="Abusive")
    assert client.get(url).json()["count"] == 0
    grade = client.get(f"{BASE}/grades/{order.listing.grade_id}/").json()
    assert grade["review_count"] == 0
    assert grade["completed_orders"] == 1


def test_top_sellers_lists_only_approved_sellers_with_public_offers(client, market):
    _seller()  # approved, but has no public offer
    _u, suspended = _seller()
    _offer(suspended, market["grade"])
    _set_status(suspended, SellerVerificationStatus.SUSPENDED)
    data = client.get(f"{BASE}/sellers/top/").json()
    assert len(data) == 2
    assert all(s["categories"] == ["Polypropylene"] for s in data)
    assert data[0]["state"] in {"Gujarat", "Delhi"}


# --- Booking Mode B from a public offer ----------------------------------------------------


def test_customer_can_request_a_quote_from_a_public_offer(
    client, customer_with_org, do_login, csrf, market
):
    user, _org = customer_with_org
    listing = market["gujarat"].listings.get(grade=market["grade"])
    assert do_login(client, user).status_code == 200
    response = client.post(
        "/api/v1/requirements/mine/",
        {"listing": str(listing.id), "quantity_kg": "5000", "delivery_city": "Delhi"},
        format="json",
        **csrf(client),
    )
    assert response.status_code == 201, response.json()
    requirement = Requirement.objects.get(public_id=response.json()["public_id"])
    assert requirement.booking_mode == RequirementBookingMode.MODE_B
    assert requirement.grade_id == market["grade"].id
    assignment = RequirementAssignment.objects.get(requirement=requirement)
    assert assignment.seller_profile_id == market["gujarat"].id


def test_mode_b_rejects_a_non_public_offer(client, customer_with_org, do_login, csrf, market):
    user, _org = customer_with_org
    _u, pending = _seller()
    hidden = _offer(pending, market["grade"])
    _set_status(pending, SellerVerificationStatus.SUSPENDED)
    assert do_login(client, user).status_code == 200
    response = client.post(
        "/api/v1/requirements/mine/",
        {"listing": str(hidden.id), "quantity_kg": "5000"},
        format="json",
        **csrf(client),
    )
    assert response.status_code == 400


def test_mode_b_rejects_an_offer_for_a_different_grade(
    client, customer_with_org, do_login, csrf, market
):
    user, _org = customer_with_org
    listing = market["gujarat"].listings.get(grade=market["grade"])
    assert do_login(client, user).status_code == 200
    response = client.post(
        "/api/v1/requirements/mine/",
        {"listing": str(listing.id), "grade": str(market["other"].id), "quantity_kg": "5000"},
        format="json",
        **csrf(client),
    )
    assert response.status_code == 400
    assert Requirement.objects.count() == 0
