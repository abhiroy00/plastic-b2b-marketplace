"""Synthetic test data only. Phase 11 (communication, notifications side):
in-app (+ dev-only email, D-16) notifications fired on the "key status change"
transitions agreed in D-16 - requirement assignment, quotation shared, order
confirmed/payment failed/dispatched/delivered/completed. No real email
provider, SMS or WhatsApp is exercised (D-16: dev-only console/Mailpit,
in-app + email only for this phase)."""

from decimal import Decimal

import pytest

from apps.assignments.services import accept_assignment, assign_sellers
from apps.inventory.models import InventoryTransactionType
from apps.inventory.services import adjust_inventory, approve_listing, create_listing
from apps.logistics.services import complete_order, dispatch_order, mark_shipment_delivered
from apps.notifications.models import Notification, NotificationType
from apps.notifications.selectors import notifications_for_user, unread_count_for_user
from apps.notifications.services import mark_all_read, mark_read, notify
from apps.orders.models import Order, OrderStatus
from apps.orders.services import mark_payment_confirmed, mark_payment_failed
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

MINE_URL = "/api/v1/notifications/mine/"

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


def _assigned_requirement(customer_with_org):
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
    return user, org, requirement, seller_user, profile, listing, assignment


def _processing_order(customer_with_org):
    user, org, _requirement, seller_user, profile, listing, assignment = _assigned_requirement(
        customer_with_org
    )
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


# --- Service layer ---------------------------------------------------------


def test_notify_creates_notification_and_is_idempotent_free_function(customer):
    notification = notify(
        customer, notif_type=NotificationType.ORDER_CONFIRMED, title="Hi", body="Body text"
    )
    assert notification is not None
    assert Notification.objects.filter(user=customer).count() == 1


def test_notify_with_no_resolvable_user_is_a_safe_no_op():
    assert notify(None, notif_type=NotificationType.ORDER_CONFIRMED, title="x", body="y") is None
    assert Notification.objects.count() == 0


def test_mark_read_and_mark_all_read(customer):
    n1 = notify(customer, notif_type=NotificationType.ORDER_CONFIRMED, title="a", body="a")
    n2 = notify(customer, notif_type=NotificationType.ORDER_DELIVERED, title="b", body="b")
    assert unread_count_for_user(customer) == 2

    mark_read(n1)
    n1.refresh_from_db()
    assert n1.is_read is True
    assert n1.read_at is not None
    assert unread_count_for_user(customer) == 1

    marked = mark_all_read(customer)
    assert marked == 1
    n2.refresh_from_db()
    assert n2.is_read is True


def test_notifications_for_user_is_scoped_per_recipient(customer, seller):
    notify(customer, notif_type=NotificationType.ORDER_CONFIRMED, title="a", body="a")
    notify(seller, notif_type=NotificationType.ORDER_CONFIRMED, title="b", body="b")
    assert notifications_for_user(customer).count() == 1
    assert notifications_for_user(seller).count() == 1


# --- Hooks: each "key status change" fires the right notification ----------


def test_assign_sellers_notifies_the_seller(customer_with_org):
    _user, _org, requirement, seller_user, _profile, _listing, _assignment = _assigned_requirement(
        customer_with_org
    )
    notification = Notification.objects.get(
        user=seller_user, notif_type=NotificationType.REQUIREMENT_ASSIGNED
    )
    assert requirement.public_id in notification.body


def test_share_quotation_notifies_the_customer(customer_with_org):
    user, _org, _requirement, seller_user, _profile, listing, assignment = _assigned_requirement(
        customer_with_org
    )
    accept_assignment(assignment, actor=None)
    quotation = submit_quotation_service(
        assignment, data=dict(QUOTE_DATA, listing=listing), actor=seller_user
    )
    share_quotation(quotation, actor=None)

    assert Notification.objects.filter(
        user=user, notif_type=NotificationType.QUOTATION_SHARED
    ).exists()


def test_confirm_order_notifies_the_seller(customer_with_org):
    user, _org, _requirement, seller_user, _profile, listing, assignment = _assigned_requirement(
        customer_with_org
    )
    accept_assignment(assignment, actor=None)
    quotation = submit_quotation_service(
        assignment, data=dict(QUOTE_DATA, listing=listing), actor=seller_user
    )
    quotation = share_quotation(quotation, actor=None)
    approve_quotation(quotation, actor=user)

    assert Notification.objects.filter(
        user=seller_user, notif_type=NotificationType.ORDER_CONFIRMED
    ).exists()


def test_mark_payment_failed_notifies_the_customer(customer_with_org):
    user, _org, _seller_user, _profile, order = _processing_order(customer_with_org)
    order.status = OrderStatus.PAYMENT_PENDING
    order.save(update_fields=["status"])

    mark_payment_failed(order, actor=None, reason="Card declined")

    assert Notification.objects.filter(
        user=user, notif_type=NotificationType.ORDER_PAYMENT_FAILED
    ).exists()


def test_dispatch_and_deliver_and_complete_notify_the_right_party(customer_with_org):
    user, _org, seller_user, _profile, order = _processing_order(customer_with_org)

    dispatch_order(order, actor=seller_user)
    assert Notification.objects.filter(
        user=user, notif_type=NotificationType.ORDER_DISPATCHED
    ).exists()

    from apps.logistics.services import mark_shipment_in_transit

    mark_shipment_in_transit(order, actor=seller_user)
    mark_shipment_delivered(order, actor=seller_user)
    assert Notification.objects.filter(
        user=user, notif_type=NotificationType.ORDER_DELIVERED
    ).exists()

    complete_order(order, actor=user)
    assert Notification.objects.filter(
        user=seller_user, notif_type=NotificationType.ORDER_COMPLETED
    ).exists()


# --- API layer --------------------------------------------------------------


def test_anonymous_cannot_access_notifications(client):
    assert client.get(MINE_URL).status_code == 401


def test_user_can_list_and_read_own_notifications(client, do_login, customer):
    notify(customer, notif_type=NotificationType.ORDER_CONFIRMED, title="Hi", body="Body")
    do_login(client, customer)

    r = client.get(MINE_URL)
    assert r.status_code == 200
    assert r.json()["results"][0]["title"] == "Hi"

    r = client.get(f"{MINE_URL}unread-count/")
    assert r.status_code == 200
    assert r.json()["unread_count"] == 1


def test_user_can_mark_read_and_mark_all_read(client, do_login, csrf, customer):
    notification = notify(
        customer, notif_type=NotificationType.ORDER_CONFIRMED, title="a", body="a"
    )
    notify(customer, notif_type=NotificationType.ORDER_DELIVERED, title="b", body="b")
    do_login(client, customer)

    r = client.post(f"{MINE_URL}{notification.id}/read/", **csrf(client))
    assert r.status_code == 200, r.json()
    assert r.json()["is_read"] is True

    r = client.post(f"{MINE_URL}read-all/", **csrf(client))
    assert r.status_code == 200, r.json()
    assert r.json()["marked"] == 1

    r = client.get(f"{MINE_URL}unread-count/")
    assert r.json()["unread_count"] == 0


def test_cannot_mark_read_another_users_notification(client, do_login, csrf, customer):
    other = CustomerFactory()
    notification = notify(other, notif_type=NotificationType.ORDER_CONFIRMED, title="a", body="a")
    do_login(client, customer)

    r = client.post(f"{MINE_URL}{notification.id}/read/", **csrf(client))
    assert r.status_code == 404


def test_user_never_sees_another_users_notifications_in_list(client, do_login, customer):
    other = CustomerFactory()
    notify(other, notif_type=NotificationType.ORDER_CONFIRMED, title="secret", body="secret")
    do_login(client, customer)

    r = client.get(MINE_URL)
    assert r.status_code == 200
    assert r.json()["results"] == []
