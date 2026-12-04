"""Synthetic test data only. Phase 11 (communications half): admin-mediated
messaging threads, one per requirement assignment (FR-COM-01's "message
history, admin-mediated messaging" half; the ERD's COMMUNICATION_THREAD/
MESSAGE entities). D-05's "customer and seller never communicate directly"
is enforced structurally: a customer- or seller-authored message is only ever
visible to its own author's side (and Super Admin); it reaches the other
party only if Super Admin re-posts it with an explicit audience."""

import pytest

from apps.assignments.services import assign_sellers
from apps.communications.models import Message, MessageAudience
from apps.communications.selectors import (
    messages_for_admin,
    messages_visible_to_customer,
    messages_visible_to_seller,
    thread_for_assignment,
)
from apps.communications.services import (
    post_admin_message,
    post_customer_message,
    post_seller_message,
)
from apps.organizations.models import MembershipRole, OrganizationType
from apps.organizations.services import add_member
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

CUSTOMER_URL = "/api/v1/communications/mine/assignments/"
SELLER_URL = "/api/v1/communications/seller/assignments/"
ADMIN_URL = "/api/v1/communications/admin/"


def _assigned_requirement(customer_with_org):
    user, org = customer_with_org
    category = MaterialCategoryFactory()
    grade = MaterialGradeFactory(category=category)
    requirement = submit_requirement(
        org, created_by=user, data={"category": category, "grade": grade, "quantity_kg": 500}
    )
    seller_user = SellerFactory()
    seller_org = OrganizationFactory(org_type=OrganizationType.SELLER)
    add_member(seller_org, seller_user, MembershipRole.OWNER)
    profile = get_or_create_seller_profile(seller_org)
    profile.status = SellerVerificationStatus.APPROVED
    profile.save(update_fields=["status"])
    from apps.inventory.services import approve_listing, create_listing

    listing = create_listing(profile, {"grade": grade, "price_per_kg": 10, "moq_kg": 1})
    approve_listing(listing, actor=None)
    (assignment,) = assign_sellers(requirement, [profile], actor=None)
    return user, org, seller_user, profile, assignment


# --- Service layer -----------------------------------------------------------


def test_customer_message_is_only_visible_to_customer_and_admin(customer_with_org):
    user, _org, _seller_user, _profile, assignment = _assigned_requirement(customer_with_org)
    post_customer_message(assignment, actor=user, body="When can you ship?")
    thread = thread_for_assignment(assignment)

    assert messages_visible_to_customer(thread).count() == 1
    assert messages_visible_to_seller(thread).count() == 0
    assert messages_for_admin(thread).count() == 1


def test_seller_message_is_only_visible_to_seller_and_admin(customer_with_org):
    _user, _org, seller_user, _profile, assignment = _assigned_requirement(customer_with_org)
    post_seller_message(assignment, actor=seller_user, body="We can ship Monday.")
    thread = thread_for_assignment(assignment)

    assert messages_visible_to_seller(thread).count() == 1
    assert messages_visible_to_customer(thread).count() == 0
    assert messages_for_admin(thread).count() == 1


def test_admin_relay_reaches_the_chosen_audience(customer_with_org):
    user, _org, _seller_user, _profile, assignment = _assigned_requirement(customer_with_org)
    post_customer_message(assignment, actor=user, body="When can you ship?")
    post_admin_message(
        assignment, actor=None, body="Customer asks about timing.", audience=MessageAudience.SELLER
    )
    thread = thread_for_assignment(assignment)

    assert messages_visible_to_seller(thread).count() == 1
    assert messages_visible_to_customer(thread).count() == 1
    assert messages_for_admin(thread).count() == 2


def test_internal_admin_note_is_never_visible_to_either_party(customer_with_org):
    _user, _org, _seller_user, _profile, assignment = _assigned_requirement(customer_with_org)
    post_admin_message(
        assignment, actor=None, body="Flag for review.", audience=MessageAudience.INTERNAL
    )
    thread = thread_for_assignment(assignment)

    assert messages_visible_to_customer(thread).count() == 0
    assert messages_visible_to_seller(thread).count() == 0
    assert messages_for_admin(thread).count() == 1


def test_thread_is_created_lazily_on_first_message(customer_with_org):
    user, _org, _seller_user, _profile, assignment = _assigned_requirement(customer_with_org)
    assert thread_for_assignment(assignment) is None

    post_customer_message(assignment, actor=user, body="Hello")
    assert thread_for_assignment(assignment) is not None
    assert Message.objects.count() == 1


# --- API layer ---------------------------------------------------------------


def test_anonymous_cannot_access_communications(client):
    assert client.get(ADMIN_URL).status_code == 401


def test_customer_can_post_and_list_their_own_messages(client, do_login, csrf, customer_with_org):
    user, _org, _seller_user, _profile, assignment = _assigned_requirement(customer_with_org)
    do_login(client, user)

    r = client.post(
        f"{CUSTOMER_URL}{assignment.id}/messages/",
        {"body": "When can you ship?"},
        format="json",
        **csrf(client),
    )
    assert r.status_code == 201, r.json()
    assert "audience" not in r.json()

    r = client.get(f"{CUSTOMER_URL}{assignment.id}/messages/")
    assert r.status_code == 200
    assert len(r.json()) == 1
    assert r.json()[0]["sender_role"] == "customer"


def test_seller_cannot_see_customer_message_until_admin_relays(
    client, do_login, csrf, customer_with_org
):
    user, _org, seller_user, _profile, assignment = _assigned_requirement(customer_with_org)
    do_login(client, user)
    client.post(
        f"{CUSTOMER_URL}{assignment.id}/messages/",
        {"body": "When can you ship?"},
        format="json",
        **csrf(client),
    )

    do_login(client, seller_user)
    r = client.get(f"{SELLER_URL}{assignment.id}/messages/")
    assert r.status_code == 200
    assert r.json() == []

    do_login(client, user)  # back to no-op; admin relay happens via admin endpoint below


def test_admin_sees_both_sides_and_can_relay(client, do_login, csrf, customer_with_org, admin_user):
    user, _org, seller_user, _profile, assignment = _assigned_requirement(customer_with_org)
    do_login(client, user)
    client.post(
        f"{CUSTOMER_URL}{assignment.id}/messages/",
        {"body": "When can you ship?"},
        format="json",
        **csrf(client),
    )

    do_login(client, admin_user)
    r = client.get(f"{ADMIN_URL}assignments/{assignment.id}/messages/")
    assert r.status_code == 200
    assert len(r.json()) == 1
    assert r.json()[0]["audience"] == "customer"

    r = client.post(
        f"{ADMIN_URL}assignments/{assignment.id}/messages/",
        {"body": "Customer asks about timing.", "audience": "seller"},
        format="json",
        **csrf(client),
    )
    assert r.status_code == 201, r.json()

    r = client.get(ADMIN_URL)
    assert r.status_code == 200
    assert r.json()["results"][0]["message_count"] == 2

    do_login(client, seller_user)
    r = client.get(f"{SELLER_URL}{assignment.id}/messages/")
    assert r.status_code == 200
    assert len(r.json()) == 1
    assert r.json()[0]["body"] == "Customer asks about timing."


def test_customer_cannot_access_another_customers_assignment_thread(
    client, do_login, csrf, customer_with_org
):
    _user, _org, _seller_user, _profile, assignment = _assigned_requirement(customer_with_org)

    other = CustomerFactory()
    other_org = OrganizationFactory(org_type=OrganizationType.CUSTOMER)
    add_member(other_org, other, MembershipRole.OWNER)
    do_login(client, other)

    r = client.get(f"{CUSTOMER_URL}{assignment.id}/messages/")
    assert r.status_code == 404


def test_seller_cannot_access_another_sellers_assignment_thread(
    client, do_login, csrf, customer_with_org
):
    _user, _org, _seller_user, _profile, assignment = _assigned_requirement(customer_with_org)

    other_seller = SellerFactory()
    other_org = OrganizationFactory(org_type=OrganizationType.SELLER)
    add_member(other_org, other_seller, MembershipRole.OWNER)
    do_login(client, other_seller)

    r = client.get(f"{SELLER_URL}{assignment.id}/messages/")
    assert r.status_code == 404


def test_non_admin_cannot_access_admin_communications_endpoints(
    client, do_login, customer_with_org
):
    user, _ = customer_with_org
    do_login(client, user)
    assert client.get(ADMIN_URL).status_code == 403


def test_message_body_cannot_be_blank(client, do_login, csrf, customer_with_org):
    user, _org, _seller_user, _profile, assignment = _assigned_requirement(customer_with_org)
    do_login(client, user)

    r = client.post(
        f"{CUSTOMER_URL}{assignment.id}/messages/", {"body": ""}, format="json", **csrf(client)
    )
    assert r.status_code == 400
