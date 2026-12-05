"""Synthetic test data only. Phase 5: RFQ submission, admin review and tracking (Mode A).
Phase 6: customer-selected seller (Mode B), reusing the same services."""

from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError

from apps.requirements.models import RequirementBookingMode, RequirementStatus
from apps.requirements.services import (
    cancel_requirement,
    escalate_requirement,
    submit_requirement,
)

from .factories import MaterialCategoryFactory, MaterialGradeFactory

pytestmark = pytest.mark.django_db

MINE_URL = "/api/v1/requirements/mine/"
ADMIN_URL = "/api/v1/requirements/admin/"


def _data(category, **extra):
    return {"category": category, "grade": None, "quantity_kg": Decimal("500"), **extra}


# --- Service layer -----------------------------------------------------------------


def test_submit_requirement_generates_a_year_scoped_public_id(customer_with_org):
    user, org = customer_with_org
    category = MaterialCategoryFactory()
    requirement = submit_requirement(org, created_by=user, data=_data(category))
    assert requirement.status == RequirementStatus.SUBMITTED
    year = requirement.created_at.year
    assert requirement.public_id.startswith(f"RFQ-{year}-")


def test_cancel_requirement_from_submitted(customer_with_org):
    user, org = customer_with_org
    category = MaterialCategoryFactory()
    requirement = submit_requirement(org, created_by=user, data=_data(category))
    requirement = cancel_requirement(requirement, actor=user, reason="No longer needed")
    assert requirement.status == RequirementStatus.CANCELLED
    assert requirement.cancelled_reason == "No longer needed"


def test_cannot_cancel_an_already_cancelled_requirement(customer_with_org):
    user, org = customer_with_org
    category = MaterialCategoryFactory()
    requirement = submit_requirement(org, created_by=user, data=_data(category))
    cancel_requirement(requirement, actor=user, reason="first")
    with pytest.raises(ValidationError):
        cancel_requirement(requirement, actor=user, reason="second")


def test_escalate_requirement_sets_flag_and_note(customer_with_org):
    user, org = customer_with_org
    category = MaterialCategoryFactory()
    requirement = submit_requirement(org, created_by=user, data=_data(category))
    requirement = escalate_requirement(requirement, note="Customer called twice")
    assert requirement.is_escalated is True
    assert requirement.escalation_note == "Customer called twice"


# --- API layer -----------------------------------------------------------------


def test_anonymous_cannot_access_requirements(client):
    assert client.get(MINE_URL).status_code == 401


def test_customer_can_submit_and_list_own_requirements(client, do_login, csrf, customer_with_org):
    user, _ = customer_with_org
    category = MaterialCategoryFactory()
    do_login(client, user)
    r = client.post(
        MINE_URL,
        {"category": str(category.id), "quantity_kg": "250.5"},
        format="json",
        **csrf(client),
    )
    assert r.status_code == 201, r.json()
    body = r.json()
    assert body["status"] == "submitted"
    assert body["public_id"]

    r = client.get(MINE_URL)
    assert r.status_code == 200
    assert len(r.json()) == 1


def test_grade_must_belong_to_the_selected_category(client, do_login, csrf, customer_with_org):
    user, _ = customer_with_org
    category = MaterialCategoryFactory()
    other_category = MaterialCategoryFactory()
    grade = MaterialGradeFactory(category=other_category)
    do_login(client, user)
    r = client.post(
        MINE_URL,
        {"category": str(category.id), "grade": str(grade.id), "quantity_kg": "10"},
        format="json",
        **csrf(client),
    )
    assert r.status_code == 400


def test_seller_cannot_submit_a_requirement(client, do_login, seller):
    do_login(client, seller)
    r = client.get(MINE_URL)
    assert r.status_code == 403


def test_customer_cannot_see_another_customers_requirement(client, do_login, customer_with_org):
    user, org = customer_with_org
    category = MaterialCategoryFactory()
    requirement = submit_requirement(org, created_by=user, data=_data(category))

    from apps.organizations.models import MembershipRole, OrganizationType
    from apps.organizations.services import add_member

    from .factories import CustomerFactory, OrganizationFactory

    other_user = CustomerFactory()
    other_org = OrganizationFactory(org_type=OrganizationType.CUSTOMER)
    add_member(other_org, other_user, MembershipRole.OWNER)
    do_login(client, other_user)
    r = client.get(f"{MINE_URL}{requirement.id}/")
    assert r.status_code == 404


def test_customer_response_never_exposes_escalation_fields(client, do_login, customer_with_org):
    user, org = customer_with_org
    category = MaterialCategoryFactory()
    requirement = submit_requirement(org, created_by=user, data=_data(category))
    escalate_requirement(requirement, note="internal admin note")
    do_login(client, user)
    r = client.get(f"{MINE_URL}{requirement.id}/")
    assert r.status_code == 200
    assert "is_escalated" not in r.json()
    assert "escalation_note" not in r.json()


def test_customer_can_cancel_own_requirement(client, do_login, csrf, customer_with_org):
    user, org = customer_with_org
    category = MaterialCategoryFactory()
    requirement = submit_requirement(org, created_by=user, data=_data(category))
    do_login(client, user)
    r = client.post(
        f"{MINE_URL}{requirement.id}/cancel/",
        {"reason": "changed my mind"},
        format="json",
        **csrf(client),
    )
    assert r.status_code == 200
    assert r.json()["status"] == "cancelled"


def test_admin_list_includes_customer_organization_identity(
    client, do_login, customer_with_org, admin_user
):
    user, org = customer_with_org
    category = MaterialCategoryFactory()
    submit_requirement(org, created_by=user, data=_data(category))
    do_login(client, admin_user)
    r = client.get(ADMIN_URL)
    assert r.status_code == 200
    assert r.json()["results"][0]["organization_name"] == org.name


def test_admin_can_escalate_and_cancel(client, do_login, csrf, customer_with_org, admin_user):
    user, org = customer_with_org
    category = MaterialCategoryFactory()
    requirement = submit_requirement(org, created_by=user, data=_data(category))
    do_login(client, admin_user)

    r = client.post(
        f"{ADMIN_URL}{requirement.id}/escalate/",
        {"note": "needs attention"},
        format="json",
        **csrf(client),
    )
    assert r.status_code == 200
    assert r.json()["is_escalated"] is True

    r = client.post(
        f"{ADMIN_URL}{requirement.id}/cancel/",
        {"reason": "duplicate request"},
        format="json",
        **csrf(client),
    )
    assert r.status_code == 200
    assert r.json()["status"] == "cancelled"


def test_non_admin_cannot_access_admin_requirement_endpoints(client, do_login, customer_with_org):
    user, _ = customer_with_org
    do_login(client, user)
    r = client.get(ADMIN_URL)
    assert r.status_code == 403


# --- Phase 6: Booking Mode B (customer-selected seller) -----------------------------


def _seller_with_matching_listing(grade):
    from apps.inventory.services import approve_listing, create_listing
    from apps.organizations.models import MembershipRole, OrganizationType
    from apps.organizations.services import add_member
    from apps.sellers.models import SellerVerificationStatus
    from apps.sellers.services import get_or_create_seller_profile

    from .factories import OrganizationFactory, SellerFactory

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


def test_mode_b_submission_assigns_the_chosen_seller_immediately(customer_with_org):
    user, org = customer_with_org
    category = MaterialCategoryFactory()
    grade = MaterialGradeFactory(category=category)
    _, profile = _seller_with_matching_listing(grade)

    requirement = submit_requirement(
        org,
        created_by=user,
        data={"category": category, "grade": grade, "quantity_kg": Decimal("100")},
        selected_seller_profile=profile,
    )

    assert requirement.booking_mode == RequirementBookingMode.MODE_B
    assert requirement.category_id == category.id
    assert requirement.status == RequirementStatus.ASSIGNED
    assignment = requirement.assignments.get()
    assert assignment.seller_profile_id == profile.id


def test_mode_b_submission_with_an_ineligible_seller_is_rolled_back(customer_with_org):
    from apps.requirements.models import Requirement

    user, org = customer_with_org
    category = MaterialCategoryFactory()
    grade = MaterialGradeFactory(category=category)
    other_category = MaterialCategoryFactory()
    other_grade = MaterialGradeFactory(category=other_category)
    _, mismatched_profile = _seller_with_matching_listing(other_grade)

    with pytest.raises(ValidationError):
        submit_requirement(
            org,
            created_by=user,
            data={"category": category, "grade": grade, "quantity_kg": Decimal("100")},
            selected_seller_profile=mismatched_profile,
        )

    assert not Requirement.objects.filter(created_by=user).exists()


def test_mode_a_submission_defaults_booking_mode(customer_with_org):
    user, org = customer_with_org
    category = MaterialCategoryFactory()
    requirement = submit_requirement(org, created_by=user, data=_data(category))
    assert requirement.booking_mode == RequirementBookingMode.MODE_A


def test_category_can_be_omitted_when_grade_is_given(client, do_login, csrf, customer_with_org):
    """The serializer derives category from grade (needed for Mode B's "Request
    this seller" flow, which only has a listing's grade)."""
    user, _ = customer_with_org
    category = MaterialCategoryFactory()
    grade = MaterialGradeFactory(category=category)
    do_login(client, user)
    r = client.post(
        MINE_URL,
        {"grade": str(grade.id), "quantity_kg": "50"},
        format="json",
        **csrf(client),
    )
    assert r.status_code == 201, r.json()
    assert r.json()["category"] == str(category.id)


def test_api_mode_b_submission_creates_an_assigned_requirement_with_pending_assignment(
    client, do_login, csrf, customer_with_org
):
    user, _ = customer_with_org
    category = MaterialCategoryFactory()
    grade = MaterialGradeFactory(category=category)
    _, profile = _seller_with_matching_listing(grade)
    do_login(client, user)

    r = client.post(
        MINE_URL,
        {"grade": str(grade.id), "quantity_kg": "100", "seller_profile": str(profile.id)},
        format="json",
        **csrf(client),
    )
    assert r.status_code == 201, r.json()
    body = r.json()
    assert body["booking_mode"] == "mode_b"
    assert body["status"] == "assigned"
    assert "seller_profile" not in body


def test_api_mode_b_submission_with_ineligible_seller_returns_400(
    client, do_login, csrf, customer_with_org
):
    user, _ = customer_with_org
    category = MaterialCategoryFactory()
    grade = MaterialGradeFactory(category=category)
    other_category = MaterialCategoryFactory()
    other_grade = MaterialGradeFactory(category=other_category)
    _, mismatched_profile = _seller_with_matching_listing(other_grade)
    do_login(client, user)

    r = client.post(
        MINE_URL,
        {
            "grade": str(grade.id),
            "quantity_kg": "100",
            "seller_profile": str(mismatched_profile.id),
        },
        format="json",
        **csrf(client),
    )
    assert r.status_code == 400
