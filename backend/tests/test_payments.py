"""Synthetic test data only. Phase 9: Razorpay payment (dev stub - no real
credentials in this environment, FEATURE_FLAGS['RAZORPAY'] is off), GST/
commission snapshot at confirmation (D-02/D-04, flat configurable rates),
invoice generation (D-01), and manual seller payout tracking (D-03)."""

from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError

from apps.assignments.services import accept_assignment, assign_sellers
from apps.inventory.models import InventoryTransactionType
from apps.inventory.services import adjust_inventory, approve_listing, create_listing
from apps.orders.models import Order, OrderStatus
from apps.organizations.models import MembershipRole, OrganizationType
from apps.organizations.services import add_member
from apps.payments.models import Invoice, Payment, PaymentStatus, SellerPayout, SellerPayoutStatus
from apps.payments.selectors import (
    commission_percent,
    gst_percent,
    set_commission_percent,
    set_gst_percent,
)
from apps.payments.services import (
    confirm_payment,
    create_payment_order,
    fail_payment,
    mark_payout_paid,
)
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

CUSTOMER_URL = "/api/v1/payments/mine/orders/"
ADMIN_URL = "/api/v1/payments/admin/"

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


def _order_awaiting_payment(customer_with_org):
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
    assert order.status == OrderStatus.PAYMENT_PENDING
    return user, org, seller_user, profile, order


# --- Service layer: Razorpay dev stub, confirmation, GST/commission -----------------


def test_create_payment_order_uses_dev_stub_without_real_razorpay(customer_with_org):
    user, _org, _seller_user, _profile, order = _order_awaiting_payment(customer_with_org)

    payment = create_payment_order(order, actor=user)
    assert payment.status == PaymentStatus.CREATED
    assert payment.razorpay_order_id.startswith("order_dev_")
    assert payment.amount == order.total_amount


def test_create_payment_order_is_idempotent(customer_with_org):
    user, _org, _seller_user, _profile, order = _order_awaiting_payment(customer_with_org)

    first = create_payment_order(order, actor=user)
    second = create_payment_order(order, actor=user)
    assert first.id == second.id
    assert Payment.objects.filter(order=order).count() == 1


def test_confirm_payment_snapshots_gst_and_commission_and_queues_payout(customer_with_org):
    user, _org, _seller_user, profile, order = _order_awaiting_payment(customer_with_org)
    create_payment_order(order, actor=user)
    set_gst_percent(Decimal("18.00"))
    set_commission_percent(Decimal("5.00"))

    payment = confirm_payment(order, razorpay_payment_id="pay_dev_123", actor=user)
    assert payment.status == PaymentStatus.PAID
    assert payment.gst_percent == Decimal("18.00")
    assert payment.gst_amount == (order.total_amount * Decimal("18.00") / 100).quantize(
        Decimal("0.01")
    )
    assert payment.commission_percent == Decimal("5.00")
    expected_commission = (order.total_amount * Decimal("5.00") / 100).quantize(Decimal("0.01"))
    assert payment.commission_amount == expected_commission
    assert payment.seller_net_amount == order.total_amount - expected_commission

    order.refresh_from_db()
    assert order.status == OrderStatus.PROCESSING

    invoice = Invoice.objects.get(order=order)
    assert invoice.public_id.startswith("INV-")
    assert invoice.gst_amount == payment.gst_amount
    assert invoice.pdf_file.name

    payout = SellerPayout.objects.get(order=order)
    assert payout.seller_profile_id == profile.id
    assert payout.amount == payment.seller_net_amount
    assert payout.status == SellerPayoutStatus.PENDING


def test_confirm_payment_is_idempotent(customer_with_org):
    user, _org, _seller_user, _profile, order = _order_awaiting_payment(customer_with_org)
    create_payment_order(order, actor=user)

    first = confirm_payment(order, razorpay_payment_id="pay_dev_1", actor=user)
    second = confirm_payment(order, razorpay_payment_id="pay_dev_1", actor=user)
    assert first.id == second.id
    assert Invoice.objects.filter(order=order).count() == 1
    assert SellerPayout.objects.filter(order=order).count() == 1


def test_confirm_payment_without_a_payment_order_is_rejected(customer_with_org):
    user, _org, _seller_user, _profile, order = _order_awaiting_payment(customer_with_org)

    with pytest.raises(ValidationError):
        confirm_payment(order, razorpay_payment_id="pay_dev_1", actor=user)


def test_fail_payment_transitions_order_back_to_payment_failed(customer_with_org):
    user, _org, _seller_user, _profile, order = _order_awaiting_payment(customer_with_org)
    create_payment_order(order, actor=user)

    payment = fail_payment(order, reason="Card declined", actor=user)
    assert payment.status == PaymentStatus.FAILED
    order.refresh_from_db()
    assert order.status == OrderStatus.PAYMENT_FAILED


def test_mark_payout_paid(customer_with_org):
    user, _org, _seller_user, _profile, order = _order_awaiting_payment(customer_with_org)
    create_payment_order(order, actor=user)
    confirm_payment(order, razorpay_payment_id="pay_dev_1", actor=user)
    payout = SellerPayout.objects.get(order=order)

    payout = mark_payout_paid(payout, actor=user, note="Bank transfer done")
    assert payout.status == SellerPayoutStatus.PAID
    assert payout.paid_at is not None

    with pytest.raises(ValidationError):
        mark_payout_paid(payout, actor=user)


def test_platform_settings_default_and_override():
    assert gst_percent() == Decimal("18.00")
    assert commission_percent() == Decimal("5.00")
    set_gst_percent(Decimal("12.00"))
    set_commission_percent(Decimal("7.50"))
    assert gst_percent() == Decimal("12.00")
    assert commission_percent() == Decimal("7.50")


# --- API layer -----------------------------------------------------------------


def test_anonymous_cannot_access_payments(client):
    assert client.get(ADMIN_URL).status_code == 401


def test_customer_creates_and_confirms_payment_then_downloads_invoice(
    client, do_login, csrf, customer_with_org
):
    user, _org, _seller_user, _profile, order = _order_awaiting_payment(customer_with_org)
    do_login(client, user)

    r = client.post(f"{CUSTOMER_URL}{order.id}/create/", **csrf(client))
    assert r.status_code == 201, r.json()
    assert r.json()["razorpay_order_id"].startswith("order_dev_")

    r = client.post(
        f"{CUSTOMER_URL}{order.id}/confirm/",
        {"razorpay_payment_id": "pay_dev_999"},
        format="json",
        **csrf(client),
    )
    assert r.status_code == 200, r.json()
    assert r.json()["status"] == "paid"

    r = client.get(f"{CUSTOMER_URL}{order.id}/invoice/")
    assert r.status_code == 200
    assert r["Content-Disposition"].startswith("attachment;")


def test_customer_cannot_create_payment_for_another_customers_order(
    client, do_login, csrf, customer_with_org
):
    _, _org, _seller_user, _profile, order = _order_awaiting_payment(customer_with_org)

    from .factories import CustomerFactory

    other_user = CustomerFactory()
    other_org = OrganizationFactory(org_type=OrganizationType.CUSTOMER)
    add_member(other_org, other_user, MembershipRole.OWNER)
    do_login(client, other_user)

    r = client.post(f"{CUSTOMER_URL}{order.id}/create/", **csrf(client))
    assert r.status_code == 404


def test_non_admin_cannot_access_admin_payment_endpoints(client, do_login, customer_with_org):
    user, _ = customer_with_org
    do_login(client, user)
    assert client.get(ADMIN_URL).status_code == 403
    assert client.get(f"{ADMIN_URL}payouts/").status_code == 403
    assert client.get(f"{ADMIN_URL}settings/").status_code == 403


def test_admin_payment_payout_and_settings_flow(
    client, do_login, csrf, customer_with_org, admin_user
):
    user, _org, _seller_user, _profile, order = _order_awaiting_payment(customer_with_org)
    create_payment_order(order, actor=user)
    confirm_payment(order, razorpay_payment_id="pay_dev_1", actor=user)
    payout = SellerPayout.objects.get(order=order)

    do_login(client, admin_user)
    r = client.get(ADMIN_URL)
    assert r.status_code == 200
    assert r.json()["results"][0]["commission_amount"]

    r = client.get(f"{ADMIN_URL}orders/{order.id}/invoice/")
    assert r.status_code == 200

    r = client.get(f"{ADMIN_URL}payouts/")
    assert r.status_code == 200
    assert r.json()["results"][0]["seller_organization_name"]

    r = client.post(f"{ADMIN_URL}payouts/{payout.id}/mark-paid/", **csrf(client))
    assert r.status_code == 200, r.json()
    assert r.json()["status"] == "paid"

    r = client.get(f"{ADMIN_URL}settings/")
    assert r.status_code == 200
    assert r.json() == {"gst_percent": "18.00", "commission_percent": "5.00"}

    r = client.put(
        f"{ADMIN_URL}settings/",
        {"gst_percent": "12.00", "commission_percent": "7.50"},
        format="json",
        **csrf(client),
    )
    assert r.status_code == 200, r.json()
    assert r.json() == {"gst_percent": "12.00", "commission_percent": "7.50"}
