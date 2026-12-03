"""Synthetic test data only. Phase 7: seller quoting, admin review, customer
compare/approve. D-06 (resolved): the seller is identified to the customer by
public ID only. D-08 (resolved): fixed 7-day validity, auto-expiry via Celery
Beat."""

from datetime import timedelta
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.utils import timezone

from apps.assignments.services import accept_assignment, assign_sellers
from apps.inventory.models import InventoryTransactionType
from apps.inventory.services import adjust_inventory, approve_listing, create_listing
from apps.organizations.models import MembershipRole, OrganizationType
from apps.organizations.services import add_member
from apps.quotations.models import DEFAULT_VALIDITY_DAYS, Quotation, QuotationStatus
from apps.quotations.services import (
    approve_quotation,
    expire_due_quotations,
    expire_quotation,
    reject_quotation,
    request_revision,
    share_quotation,
)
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

MINE_URL = "/api/v1/quotations/mine/"
ADMIN_URL = "/api/v1/quotations/admin/"
CUSTOMER_URL = "/api/v1/quotations/customer/"

QUOTE_DATA = {"price_per_kg": Decimal("95.50"), "quantity_kg": Decimal("500")}


def _seller_with_listing(grade):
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
        change_kg=Decimal("1000"),
        transaction_type=InventoryTransactionType.RESTOCK,
        note="Initial stock",
        actor=None,
    )
    return user, profile, listing


def _accepted_assignment(customer_with_org, category, grade):
    user, org = customer_with_org
    requirement = submit_requirement(
        org,
        created_by=user,
        data={"category": category, "grade": grade, "quantity_kg": Decimal("500")},
    )
    seller_user, profile, listing = _seller_with_listing(grade)
    (assignment,) = assign_sellers(requirement, [profile], actor=None)
    accept_assignment(assignment, actor=None)
    return seller_user, assignment, listing


def _quote_data(listing, **overrides):
    data = dict(QUOTE_DATA, listing=listing)
    data.update(overrides)
    return data


# --- Service layer -----------------------------------------------------------------


def test_submit_quotation_creates_a_year_scoped_public_id(customer_with_org):
    category = MaterialCategoryFactory()
    grade = MaterialGradeFactory(category=category)
    seller_user, assignment, listing = _accepted_assignment(customer_with_org, category, grade)

    quotation = submit_quotation_service(assignment, data=_quote_data(listing), actor=seller_user)
    assert quotation.status == QuotationStatus.SUBMITTED
    assert quotation.version == 1
    year = quotation.created_at.year
    assert quotation.public_id.startswith(f"QT-{year}-")


def test_cannot_submit_a_quotation_for_a_pending_assignment(customer_with_org):
    category = MaterialCategoryFactory()
    grade = MaterialGradeFactory(category=category)
    user, org = customer_with_org
    requirement = submit_requirement(
        org, created_by=user, data={"category": category, "quantity_kg": Decimal("500")}
    )
    seller_user, profile, listing = _seller_with_listing(grade)
    (assignment,) = assign_sellers(requirement, [profile], actor=None)

    with pytest.raises(ValidationError):
        submit_quotation_service(assignment, data=_quote_data(listing), actor=seller_user)


def test_revision_cycle_increments_version(customer_with_org):
    category = MaterialCategoryFactory()
    grade = MaterialGradeFactory(category=category)
    seller_user, assignment, listing = _accepted_assignment(customer_with_org, category, grade)
    quotation = submit_quotation_service(assignment, data=_quote_data(listing), actor=seller_user)

    quotation = request_revision(quotation, actor=None, note="Please lower the price")
    assert quotation.status == QuotationStatus.REVISION_REQUESTED

    revised = _quote_data(listing, price_per_kg=Decimal("90.00"))
    quotation = submit_quotation_service(assignment, data=revised, actor=seller_user)
    assert quotation.version == 2
    assert quotation.status == QuotationStatus.SUBMITTED
    assert quotation.price_per_kg == Decimal("90.00")
    assert Quotation.objects.filter(assignment=assignment).count() == 1


def test_cannot_resubmit_a_shared_quotation(customer_with_org):
    category = MaterialCategoryFactory()
    grade = MaterialGradeFactory(category=category)
    seller_user, assignment, listing = _accepted_assignment(customer_with_org, category, grade)
    quotation = submit_quotation_service(assignment, data=_quote_data(listing), actor=seller_user)
    share_quotation(quotation, actor=None)

    with pytest.raises(ValidationError):
        submit_quotation_service(assignment, data=_quote_data(listing), actor=seller_user)


def test_share_quotation_sets_default_validity(customer_with_org):
    category = MaterialCategoryFactory()
    grade = MaterialGradeFactory(category=category)
    seller_user, assignment, listing = _accepted_assignment(customer_with_org, category, grade)
    quotation = submit_quotation_service(assignment, data=_quote_data(listing), actor=seller_user)

    quotation = share_quotation(quotation, actor=None)
    assert quotation.status == QuotationStatus.SHARED
    assert quotation.shared_at is not None
    assert quotation.expires_at == quotation.shared_at + timedelta(days=DEFAULT_VALIDITY_DAYS)


def test_approve_quotation_from_shared(customer_with_org):
    category = MaterialCategoryFactory()
    grade = MaterialGradeFactory(category=category)
    seller_user, assignment, listing = _accepted_assignment(customer_with_org, category, grade)
    quotation = submit_quotation_service(assignment, data=_quote_data(listing), actor=seller_user)
    quotation = share_quotation(quotation, actor=None)

    quotation = approve_quotation(quotation, actor=None)
    assert quotation.status == QuotationStatus.APPROVED
    assert quotation.responded_at is not None


def test_cannot_approve_an_expired_quotation(customer_with_org):
    category = MaterialCategoryFactory()
    grade = MaterialGradeFactory(category=category)
    seller_user, assignment, listing = _accepted_assignment(customer_with_org, category, grade)
    quotation = submit_quotation_service(assignment, data=_quote_data(listing), actor=seller_user)
    quotation = share_quotation(quotation, actor=None)
    quotation.expires_at = timezone.now() - timedelta(seconds=1)
    quotation.save(update_fields=["expires_at"])

    with pytest.raises(ValidationError):
        approve_quotation(quotation, actor=None)
    quotation.refresh_from_db()
    assert quotation.status == QuotationStatus.SHARED


def test_reject_quotation_from_shared(customer_with_org):
    category = MaterialCategoryFactory()
    grade = MaterialGradeFactory(category=category)
    seller_user, assignment, listing = _accepted_assignment(customer_with_org, category, grade)
    quotation = submit_quotation_service(assignment, data=_quote_data(listing), actor=seller_user)
    quotation = share_quotation(quotation, actor=None)

    quotation = reject_quotation(quotation, actor=None, reason="Price too high")
    assert quotation.status == QuotationStatus.REJECTED
    assert quotation.rejection_reason == "Price too high"


def test_expire_quotation_is_a_no_op_when_not_shared(customer_with_org):
    category = MaterialCategoryFactory()
    grade = MaterialGradeFactory(category=category)
    seller_user, assignment, listing = _accepted_assignment(customer_with_org, category, grade)
    quotation = submit_quotation_service(assignment, data=_quote_data(listing), actor=seller_user)

    quotation = expire_quotation(quotation)
    assert quotation.status == QuotationStatus.SUBMITTED


def test_expire_due_quotations_expires_only_past_validity(customer_with_org):
    category = MaterialCategoryFactory()
    grade = MaterialGradeFactory(category=category)
    seller_user, assignment, listing = _accepted_assignment(customer_with_org, category, grade)
    quotation = submit_quotation_service(assignment, data=_quote_data(listing), actor=seller_user)
    quotation = share_quotation(quotation, actor=None)
    quotation.expires_at = timezone.now() - timedelta(seconds=1)
    quotation.save(update_fields=["expires_at"])

    count = expire_due_quotations()
    assert count == 1
    quotation.refresh_from_db()
    assert quotation.status == QuotationStatus.EXPIRED


# --- API layer -----------------------------------------------------------------


def test_anonymous_cannot_access_quotations(client):
    assert client.get(MINE_URL).status_code == 401
    assert client.get(ADMIN_URL).status_code == 401
    assert client.get(CUSTOMER_URL).status_code == 401


def test_seller_submits_quotation_for_own_accepted_assignment(
    client, do_login, csrf, customer_with_org
):
    category = MaterialCategoryFactory()
    grade = MaterialGradeFactory(category=category)
    seller_user, assignment, listing = _accepted_assignment(customer_with_org, category, grade)
    do_login(client, seller_user)

    r = client.post(
        f"{MINE_URL}assignments/{assignment.id}/submit/",
        {"price_per_kg": "95.50", "quantity_kg": "500", "listing": str(listing.id)},
        format="json",
        **csrf(client),
    )
    assert r.status_code == 201, r.json()
    assert r.json()["status"] == "submitted"
    assert r.json()["public_id"]


def test_seller_cannot_submit_for_another_sellers_assignment(
    client, do_login, csrf, customer_with_org
):
    category = MaterialCategoryFactory()
    grade = MaterialGradeFactory(category=category)
    _, assignment, listing = _accepted_assignment(customer_with_org, category, grade)
    other_seller_user, _, _ = _seller_with_listing(grade)
    do_login(client, other_seller_user)

    r = client.post(
        f"{MINE_URL}assignments/{assignment.id}/submit/",
        {"price_per_kg": "95.50", "quantity_kg": "500", "listing": str(listing.id)},
        format="json",
        **csrf(client),
    )
    assert r.status_code == 403


def test_full_quotation_flow_admin_review_share_customer_approve(
    client, do_login, csrf, customer_with_org, admin_user
):
    category = MaterialCategoryFactory()
    grade = MaterialGradeFactory(category=category)
    user, _org = customer_with_org
    seller_user, assignment, listing = _accepted_assignment(customer_with_org, category, grade)

    do_login(client, seller_user)
    r = client.post(
        f"{MINE_URL}assignments/{assignment.id}/submit/",
        {"price_per_kg": "95.50", "quantity_kg": "500", "listing": str(listing.id)},
        format="json",
        **csrf(client),
    )
    quotation_id = r.json()["id"]

    # Not yet visible to the customer (still submitted, internal to seller/admin).
    do_login(client, user)
    r = client.get(CUSTOMER_URL)
    assert r.json()["results"] == []

    do_login(client, admin_user)
    r = client.get(ADMIN_URL)
    assert r.status_code == 200
    assert r.json()["results"][0]["seller_organization_name"]

    r = client.post(
        f"{ADMIN_URL}{quotation_id}/share/",
        format="json",
        **csrf(client),
    )
    assert r.status_code == 200, r.json()
    assert r.json()["status"] == "shared"

    do_login(client, user)
    r = client.get(CUSTOMER_URL)
    assert r.status_code == 200
    body = r.json()["results"][0]
    assert body["status"] == "shared"
    assert body["seller_public_id"]
    assert "seller_organization_name" not in body
    assert "assignment" not in body

    r = client.post(f"{CUSTOMER_URL}{quotation_id}/approve/", **csrf(client))
    assert r.status_code == 200, r.json()
    assert r.json()["status"] == "approved"


def test_admin_can_request_revision(client, do_login, csrf, customer_with_org, admin_user):
    category = MaterialCategoryFactory()
    grade = MaterialGradeFactory(category=category)
    seller_user, assignment, listing = _accepted_assignment(customer_with_org, category, grade)
    quotation = submit_quotation_service(assignment, data=_quote_data(listing), actor=seller_user)

    do_login(client, admin_user)
    r = client.post(
        f"{ADMIN_URL}{quotation.id}/request-revision/",
        {"note": "Please revisit pricing"},
        format="json",
        **csrf(client),
    )
    assert r.status_code == 200
    assert r.json()["status"] == "revision_requested"


def test_customer_rejects_a_shared_quotation(client, do_login, csrf, customer_with_org):
    category = MaterialCategoryFactory()
    grade = MaterialGradeFactory(category=category)
    user, _org = customer_with_org
    seller_user, assignment, listing = _accepted_assignment(customer_with_org, category, grade)
    quotation = submit_quotation_service(assignment, data=_quote_data(listing), actor=seller_user)
    quotation = share_quotation(quotation, actor=None)

    do_login(client, user)
    r = client.post(
        f"{CUSTOMER_URL}{quotation.id}/reject/",
        {"reason": "Too expensive"},
        format="json",
        **csrf(client),
    )
    assert r.status_code == 200
    assert r.json()["status"] == "rejected"


def test_customer_cannot_see_another_customers_quotation(client, do_login, csrf, customer_with_org):
    category = MaterialCategoryFactory()
    grade = MaterialGradeFactory(category=category)
    seller_user, assignment, listing = _accepted_assignment(customer_with_org, category, grade)
    quotation = submit_quotation_service(assignment, data=_quote_data(listing), actor=seller_user)
    quotation = share_quotation(quotation, actor=None)

    from .factories import CustomerFactory

    other_user = CustomerFactory()
    other_org = OrganizationFactory(org_type=OrganizationType.CUSTOMER)
    add_member(other_org, other_user, MembershipRole.OWNER)
    do_login(client, other_user)
    r = client.get(f"{CUSTOMER_URL}{quotation.id}/")
    assert r.status_code == 404


def test_non_admin_cannot_access_admin_quotation_endpoints(client, do_login, customer_with_org):
    user, _ = customer_with_org
    do_login(client, user)
    r = client.get(ADMIN_URL)
    assert r.status_code == 403


def test_seller_can_retrieve_own_quotation_detail(client, do_login, customer_with_org):
    category = MaterialCategoryFactory()
    grade = MaterialGradeFactory(category=category)
    seller_user, assignment, listing = _accepted_assignment(customer_with_org, category, grade)
    quotation = submit_quotation_service(assignment, data=_quote_data(listing), actor=seller_user)

    do_login(client, seller_user)
    r = client.get(f"{MINE_URL}{quotation.id}/")
    assert r.status_code == 200
    assert r.json()["public_id"] == quotation.public_id


def test_customer_can_retrieve_own_shared_quotation_detail(client, do_login, customer_with_org):
    category = MaterialCategoryFactory()
    grade = MaterialGradeFactory(category=category)
    user, _org = customer_with_org
    seller_user, assignment, listing = _accepted_assignment(customer_with_org, category, grade)
    quotation = submit_quotation_service(assignment, data=_quote_data(listing), actor=seller_user)
    quotation = share_quotation(quotation, actor=None)

    do_login(client, user)
    r = client.get(f"{CUSTOMER_URL}{quotation.id}/")
    assert r.status_code == 200
    assert r.json()["seller_public_id"]


def test_expire_due_quotations_task_runs(customer_with_org):
    from apps.quotations.tasks import expire_due_quotations_task

    category = MaterialCategoryFactory()
    grade = MaterialGradeFactory(category=category)
    seller_user, assignment, listing = _accepted_assignment(customer_with_org, category, grade)
    quotation = submit_quotation_service(assignment, data=_quote_data(listing), actor=seller_user)
    quotation = share_quotation(quotation, actor=None)
    quotation.expires_at = timezone.now() - timedelta(seconds=1)
    quotation.save(update_fields=["expires_at"])

    assert expire_due_quotations_task() == 1
    quotation.refresh_from_db()
    assert quotation.status == QuotationStatus.EXPIRED
