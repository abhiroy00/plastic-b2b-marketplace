"""Synthetic test data only. Phase 5: admin assignment and seller accept/reject (Mode A)."""

from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError

from apps.assignments.models import AssignmentStatus
from apps.assignments.selectors import eligible_sellers_for_requirement
from apps.assignments.services import accept_assignment, assign_sellers, reject_assignment
from apps.inventory.models import InventoryTransactionType
from apps.inventory.services import adjust_inventory, approve_listing, create_listing
from apps.organizations.models import MembershipRole, OrganizationType
from apps.organizations.services import add_member
from apps.requirements.models import RequirementStatus
from apps.requirements.services import submit_requirement

from .factories import (
    MaterialCategoryFactory,
    MaterialGradeFactory,
    OrganizationFactory,
    SellerFactory,
)

pytestmark = pytest.mark.django_db

MINE_URL = "/api/v1/assignments/mine/"
ADMIN_URL = "/api/v1/assignments/admin/"


def _requirement(customer_with_org, category, **extra):
    user, org = customer_with_org
    data = {"category": category, "grade": None, "quantity_kg": Decimal("500"), **extra}
    return submit_requirement(org, created_by=user, data=data)


def _approved_seller_with_listing(grade):
    """A fresh approved seller with an approved, active listing for ``grade``."""
    from apps.sellers.models import SellerVerificationStatus
    from apps.sellers.services import get_or_create_seller_profile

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
    return user, profile


def _approved_seller_with_stocked_listing(grade, stock_kg):
    """Same as ``_approved_seller_with_listing`` but with stock on hand."""
    from apps.sellers.models import SellerVerificationStatus
    from apps.sellers.services import get_or_create_seller_profile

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
    return user, profile


# --- Service layer -----------------------------------------------------------------


def test_eligible_sellers_matches_category_and_excludes_unapproved_listings(customer_with_org):
    category = MaterialCategoryFactory()
    grade = MaterialGradeFactory(category=category)
    requirement = _requirement(customer_with_org, category)

    _, eligible_profile = _approved_seller_with_listing(grade)

    other_category = MaterialCategoryFactory()
    other_grade = MaterialGradeFactory(category=other_category)
    _approved_seller_with_listing(other_grade)  # different category - not eligible

    eligible = list(eligible_sellers_for_requirement(requirement))
    assert eligible == [eligible_profile]


def test_eligible_sellers_sorted_by_stock_sufficiency(customer_with_org):
    """Phase 13 (suggestion only, never auto-assigned): the admin's picker sorts
    sufficient-stock sellers first, then by available stock descending - a
    rules-based surfacing of the existing selector, not a new decision."""
    category = MaterialCategoryFactory()
    grade = MaterialGradeFactory(category=category)
    requirement = _requirement(customer_with_org, category, quantity_kg=Decimal("500"))

    _, short_profile = _approved_seller_with_stocked_listing(grade, Decimal("100"))
    _, sufficient_profile = _approved_seller_with_stocked_listing(grade, Decimal("1000"))
    _, unstocked_profile = _approved_seller_with_listing(grade)

    eligible = eligible_sellers_for_requirement(requirement)
    assert [s.id for s in eligible] == [
        sufficient_profile.id,
        short_profile.id,
        unstocked_profile.id,
    ]
    assert eligible[0].available_kg == Decimal("1000")
    assert eligible[0].meets_quantity is True
    assert eligible[1].meets_quantity is False
    assert eligible[2].available_kg == Decimal("0")


def test_assign_sellers_transitions_requirement_to_assigned(customer_with_org):
    category = MaterialCategoryFactory()
    grade = MaterialGradeFactory(category=category)
    requirement = _requirement(customer_with_org, category)
    _, profile = _approved_seller_with_listing(grade)

    assign_sellers(requirement, [profile], actor=None)
    requirement.refresh_from_db()
    assert requirement.status == RequirementStatus.ASSIGNED


def test_cannot_assign_a_seller_with_no_matching_listing(customer_with_org):
    """Phase 6: assign_sellers() now validates eligibility for every caller (Mode A's
    admin picks and Mode B's customer picks alike), strengthening this existing
    Mode A guarantee."""
    category = MaterialCategoryFactory()
    other_category = MaterialCategoryFactory()
    other_grade = MaterialGradeFactory(category=other_category)
    requirement = _requirement(customer_with_org, category)
    _, mismatched_profile = _approved_seller_with_listing(other_grade)

    with pytest.raises(ValidationError):
        assign_sellers(requirement, [mismatched_profile], actor=None)


def test_cannot_assign_the_same_seller_twice(customer_with_org):
    category = MaterialCategoryFactory()
    grade = MaterialGradeFactory(category=category)
    requirement = _requirement(customer_with_org, category)
    _, profile = _approved_seller_with_listing(grade)

    assign_sellers(requirement, [profile], actor=None)
    with pytest.raises(ValidationError):
        assign_sellers(requirement, [profile], actor=None)


def test_accept_assignment_moves_requirement_to_accepted(customer_with_org):
    category = MaterialCategoryFactory()
    grade = MaterialGradeFactory(category=category)
    requirement = _requirement(customer_with_org, category)
    _, profile = _approved_seller_with_listing(grade)

    (assignment,) = assign_sellers(requirement, [profile], actor=None)
    accept_assignment(assignment, actor=None)
    requirement.refresh_from_db()
    assert requirement.status == RequirementStatus.ACCEPTED


def test_rejecting_the_only_assignment_reverts_requirement_to_submitted(customer_with_org):
    category = MaterialCategoryFactory()
    grade = MaterialGradeFactory(category=category)
    requirement = _requirement(customer_with_org, category)
    _, profile = _approved_seller_with_listing(grade)

    (assignment,) = assign_sellers(requirement, [profile], actor=None)
    reject_assignment(assignment, actor=None, reason="Out of stock")
    requirement.refresh_from_db()
    assert requirement.status == RequirementStatus.SUBMITTED


def test_rejecting_one_of_two_assignments_keeps_requirement_assigned(customer_with_org):
    category = MaterialCategoryFactory()
    grade = MaterialGradeFactory(category=category)
    requirement = _requirement(customer_with_org, category)
    _, profile_a = _approved_seller_with_listing(grade)
    _, profile_b = _approved_seller_with_listing(grade)

    assignment_a, assignment_b = assign_sellers(requirement, [profile_a, profile_b], actor=None)
    reject_assignment(assignment_a, actor=None, reason="Out of stock")
    requirement.refresh_from_db()
    assert requirement.status == RequirementStatus.ASSIGNED
    assert assignment_b.status == AssignmentStatus.PENDING


# --- API layer -----------------------------------------------------------------


def test_anonymous_cannot_access_assignments(client):
    assert client.get(MINE_URL).status_code == 401


def test_admin_assigns_sellers_and_seller_sees_only_safe_requirement_fields(
    client, do_login, csrf, customer_with_org, admin_user
):
    category = MaterialCategoryFactory()
    grade = MaterialGradeFactory(category=category)
    requirement = _requirement(customer_with_org, category)
    seller_user, profile = _approved_seller_with_listing(grade)

    do_login(client, admin_user)
    r = client.get(f"{ADMIN_URL}requirements/{requirement.id}/eligible-sellers/")
    assert r.status_code == 200
    assert str(profile.id) in [s["seller_profile_id"] for s in r.json()]

    r = client.post(
        f"{ADMIN_URL}requirements/{requirement.id}/assign/",
        {"seller_profile_ids": [str(profile.id)]},
        format="json",
        **csrf(client),
    )
    assert r.status_code == 201, r.json()

    do_login(client, seller_user)
    r = client.get(MINE_URL)
    assert r.status_code == 200
    body = r.json()["results"][0]
    requirement_body = body["requirement"]
    assert requirement_body["customer_public_id"]
    assert "organization_name" not in requirement_body
    assert "customer_organization" not in requirement_body


def test_seller_can_accept_and_reject(client, do_login, csrf, customer_with_org, admin_user):
    category = MaterialCategoryFactory()
    grade = MaterialGradeFactory(category=category)
    requirement = _requirement(customer_with_org, category)
    seller_user, profile = _approved_seller_with_listing(grade)

    from apps.assignments.services import assign_sellers

    (assignment,) = assign_sellers(requirement, [profile], actor=admin_user)

    do_login(client, seller_user)
    r = client.post(f"{MINE_URL}{assignment.id}/accept/", **csrf(client))
    assert r.status_code == 200
    assert r.json()["status"] == "accepted"


def test_seller_cannot_act_on_another_sellers_assignment(
    client, do_login, csrf, customer_with_org, admin_user
):
    category = MaterialCategoryFactory()
    grade = MaterialGradeFactory(category=category)
    requirement = _requirement(customer_with_org, category)
    _, profile = _approved_seller_with_listing(grade)
    other_seller_user, _ = _approved_seller_with_listing(grade)

    from apps.assignments.services import assign_sellers

    (assignment,) = assign_sellers(requirement, [profile], actor=admin_user)

    do_login(client, other_seller_user)
    r = client.post(f"{MINE_URL}{assignment.id}/accept/", **csrf(client))
    assert r.status_code == 403


def test_non_admin_cannot_assign_sellers(client, do_login, csrf, customer_with_org):
    category = MaterialCategoryFactory()
    requirement = _requirement(customer_with_org, category)
    user, _ = customer_with_org
    do_login(client, user)
    r = client.post(
        f"{ADMIN_URL}requirements/{requirement.id}/assign/",
        {"seller_profile_ids": []},
        format="json",
        **csrf(client),
    )
    assert r.status_code == 403
