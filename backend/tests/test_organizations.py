import uuid

import pytest
from django.core.exceptions import ValidationError

from apps.organizations.models import MembershipRole, OrganizationType
from apps.organizations.services import add_member

from .factories import AdminFactory, CustomerFactory, OrganizationFactory, SellerFactory

pytestmark = pytest.mark.django_db

URL = "/api/v1/organizations/"


@pytest.fixture
def two_customer_orgs():
    a_user, b_user = CustomerFactory(), CustomerFactory()
    org_a, org_b = OrganizationFactory(name="Org A"), OrganizationFactory(name="Org B")
    add_member(org_a, a_user, MembershipRole.OWNER)
    add_member(org_b, b_user, MembershipRole.OWNER)
    return a_user, org_a, b_user, org_b


def test_list_returns_only_own_organizations(client, do_login, two_customer_orgs):
    a_user, org_a, _, org_b = two_customer_orgs
    do_login(client, a_user)
    r = client.get(URL)
    assert r.status_code == 200
    ids = [o["id"] for o in r.json()["results"]]
    assert ids == [str(org_a.id)]
    assert r.json()["results"][0]["my_role"] == "owner"
    assert str(org_b.id) not in r.content.decode()


def test_cross_organization_retrieve_is_404_not_403(client, do_login, two_customer_orgs):
    a_user, _, _, org_b = two_customer_orgs
    do_login(client, a_user)
    r = client.get(f"{URL}{org_b.id}/")
    assert r.status_code == 404
    assert r.json()["error"]["code"] == "not_found"


def test_member_can_retrieve_own_organization(client, do_login, two_customer_orgs):
    a_user, org_a, _, _ = two_customer_orgs
    do_login(client, a_user)
    assert client.get(f"{URL}{org_a.id}/").status_code == 200


def test_seller_cannot_see_customer_organizations(client, do_login, two_customer_orgs):
    _, org_a, _, _ = two_customer_orgs
    do_login(client, SellerFactory())
    assert client.get(URL).json()["count"] == 0
    assert client.get(f"{URL}{org_a.id}/").status_code == 404


def test_super_admin_sees_all_organizations(client, do_login, two_customer_orgs):
    do_login(client, AdminFactory())
    r = client.get(URL)
    assert r.json()["count"] == 2
    assert r.json()["results"][0]["my_role"] is None


def test_unauthenticated_cannot_list(client):
    assert client.get(URL).status_code == 401


def test_unknown_uuid_is_404(client, do_login, customer):
    do_login(client, customer)
    assert client.get(f"{URL}{uuid.uuid4()}/").status_code == 404


def test_deactivated_member_sees_nothing(client, do_login, two_customer_orgs):
    from apps.organizations.selectors import organizations_for_user

    a_user = two_customer_orgs[0]
    a_user.is_active = False
    assert organizations_for_user(a_user).count() == 0


def test_organization_payload_has_no_contact_or_tax_fields(client, do_login, two_customer_orgs):
    do_login(client, two_customer_orgs[0])
    item = client.get(URL).json()["results"][0]
    assert set(item) == {"id", "name", "org_type", "is_active", "my_role", "created_at"}


def test_list_query_count_is_constant(client, do_login, django_assert_max_num_queries):
    user = CustomerFactory()
    for _ in range(8):
        add_member(OrganizationFactory(), user)
    do_login(client, user)
    with django_assert_max_num_queries(6):
        r = client.get(URL)
    assert r.json()["count"] == 8


def test_pagination_is_bounded(client, do_login):
    user = CustomerFactory()
    for _ in range(3):
        add_member(OrganizationFactory(), user)
    do_login(client, user)
    r = client.get(URL, {"page_size": 1000})
    assert len(r.json()["results"]) == 3  # capped by max_page_size=100, not unbounded
    assert set(r.json()) == {"count", "next", "previous", "results"}


def test_membership_role_must_match_org_type():
    seller_org = OrganizationFactory(org_type=OrganizationType.SELLER)
    with pytest.raises(ValidationError):
        add_member(seller_org, CustomerFactory())
    with pytest.raises(ValidationError):
        add_member(OrganizationFactory(), AdminFactory())
    add_member(seller_org, SellerFactory())  # matching types are accepted


def test_add_member_is_idempotent():
    user, org = CustomerFactory(), OrganizationFactory()
    first = add_member(org, user, MembershipRole.OWNER)
    second = add_member(org, user, MembershipRole.MEMBER)
    assert first.pk == second.pk and second.role == MembershipRole.OWNER


# --- Business profile (Phase 2) -------------------------------------------------


@pytest.fixture
def owned_org():
    owner = CustomerFactory()
    org = OrganizationFactory()
    add_member(org, owner, MembershipRole.OWNER)
    return owner, org


def test_profile_defaults_are_blank_before_any_update(client, do_login, owned_org):
    owner, org = owned_org
    do_login(client, owner)
    r = client.get(f"{URL}{org.id}/profile/")
    assert r.status_code == 200
    assert r.json()["gst_number"] == ""


def test_owner_can_set_business_profile(client, do_login, csrf, owned_org):
    owner, org = owned_org
    do_login(client, owner)
    payload = {
        "gst_number": "27ABCDE1234F1Z5",
        "contact_phone": "+91 90000 00000",
        "registered_address_line1": "1 Industrial Area",
        "registered_city": "Pune",
        "registered_state": "Maharashtra",
        "registered_postal_code": "411001",
    }
    r = client.put(f"{URL}{org.id}/profile/", payload, format="json", **csrf(client))
    assert r.status_code == 200
    assert r.json()["gst_number"] == "27ABCDE1234F1Z5"
    assert r.json()["registered_city"] == "Pune"


def test_member_cannot_edit_business_profile_only_owner_can(client, do_login, csrf):
    org = OrganizationFactory()
    member = CustomerFactory()
    add_member(org, member, MembershipRole.MEMBER)
    do_login(client, member)
    r = client.put(f"{URL}{org.id}/profile/", {"gst_number": "X"}, format="json", **csrf(client))
    assert r.status_code == 403


def test_non_member_gets_404_on_profile_not_403(client, do_login, owned_org):
    _, org = owned_org
    do_login(client, CustomerFactory())
    assert client.get(f"{URL}{org.id}/profile/").status_code == 404


def test_super_admin_can_view_and_edit_any_profile(client, do_login, csrf, owned_org):
    _, org = owned_org
    do_login(client, AdminFactory())
    assert client.get(f"{URL}{org.id}/profile/").status_code == 200
    r = client.put(f"{URL}{org.id}/profile/", {"gst_number": "Y"}, format="json", **csrf(client))
    assert r.status_code == 200
    assert r.json()["gst_number"] == "Y"


def test_profile_update_requires_csrf(client, do_login, owned_org):
    owner, org = owned_org
    do_login(client, owner)
    r = client.put(f"{URL}{org.id}/profile/", {"gst_number": "Z"}, format="json")
    assert r.status_code == 403
