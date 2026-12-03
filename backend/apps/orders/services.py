from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.audit.services import AuditAction, record_audit
from apps.core.ids import next_year_scoped_public_id
from apps.inventory.services import release_inventory, reserve_inventory
from apps.quotations.models import Quotation, QuotationStatus

from .models import Order, OrderStatus, OrderStatusHistory

_CANCELLABLE_STATUSES = {
    OrderStatus.CONFIRMED,
    OrderStatus.PAYMENT_PENDING,
    OrderStatus.PAYMENT_FAILED,
    OrderStatus.PROCESSING,
}


def _transition(order: Order, to_status: str, *, actor=None, reason: str = "") -> None:
    OrderStatusHistory.objects.create(
        order=order, from_status=order.status, to_status=to_status, actor=actor, reason=reason
    )
    order.status = to_status


@transaction.atomic
def confirm_order_from_quotation(quotation: Quotation, *, actor) -> Order:
    """Idempotent: calling this twice for the same quotation returns the same
    order rather than reserving inventory or creating a duplicate row - the
    quotation's ``OneToOneField`` on ``Order`` is the idempotency anchor
    (CLAUDE.md: row-level locking + idempotency for orders/inventory)."""
    existing = Order.objects.filter(quotation=quotation).first()
    if existing is not None:
        return existing

    if quotation.status != QuotationStatus.APPROVED:
        raise ValidationError(
            f"Cannot confirm an order while quotation status is '{quotation.status}'.",
            code="invalid_state",
        )

    order = Order.objects.create(
        public_id=next_year_scoped_public_id("ORD", 5),
        quotation=quotation,
        customer_organization=quotation.requirement.customer_organization,
        seller_profile=quotation.seller_profile,
        listing=quotation.listing,
        quantity_kg=quotation.quantity_kg,
        price_per_kg=quotation.price_per_kg,
        total_amount=quotation.price_per_kg * quotation.quantity_kg,
        status=OrderStatus.CONFIRMED,
    )
    OrderStatusHistory.objects.create(
        order=order, from_status="", to_status=OrderStatus.CONFIRMED, actor=actor
    )
    reserve_inventory(
        order.listing,
        quantity_kg=order.quantity_kg,
        actor=actor,
        note=f"Reserved for order {order.public_id}",
    )
    _transition(order, OrderStatus.PAYMENT_PENDING, actor=actor)
    order.save(update_fields=["status", "updated_at"])
    record_audit(
        AuditAction.ORDER_CONFIRMED,
        actor=actor,
        target_type="order",
        target_id=str(order.id),
        metadata={"quotation_id": str(quotation.id)},
    )
    return order


@transaction.atomic
def cancel_order(order: Order, *, actor, reason: str) -> Order:
    if order.status not in _CANCELLABLE_STATUSES:
        raise ValidationError(
            f"Cannot cancel an order while status is '{order.status}'.", code="invalid_state"
        )
    release_inventory(
        order.listing,
        quantity_kg=order.quantity_kg,
        actor=actor,
        note=f"Order {order.public_id} cancelled",
    )
    order.cancelled_at = timezone.now()
    order.cancelled_reason = reason
    _transition(order, OrderStatus.CANCELLED, actor=actor, reason=reason)
    order.save(update_fields=["status", "cancelled_at", "cancelled_reason", "updated_at"])
    return order


@transaction.atomic
def mark_payment_confirmed(order: Order, *, actor) -> Order:
    """Manual for now (Super Admin action) - automated settlement arrives with
    Razorpay in Phase 9."""
    if order.status != OrderStatus.PAYMENT_PENDING:
        raise ValidationError(
            f"Cannot confirm payment while status is '{order.status}'.", code="invalid_state"
        )
    order.payment_confirmed_at = timezone.now()
    _transition(order, OrderStatus.PROCESSING, actor=actor)
    order.save(update_fields=["status", "payment_confirmed_at", "updated_at"])
    return order


@transaction.atomic
def mark_payment_failed(order: Order, *, actor, reason: str) -> Order:
    if order.status != OrderStatus.PAYMENT_PENDING:
        raise ValidationError(
            f"Cannot mark payment failed while status is '{order.status}'.", code="invalid_state"
        )
    _transition(order, OrderStatus.PAYMENT_FAILED, actor=actor, reason=reason)
    order.save(update_fields=["status", "updated_at"])
    return order


@transaction.atomic
def retry_payment(order: Order, *, actor) -> Order:
    if order.status != OrderStatus.PAYMENT_FAILED:
        raise ValidationError(
            f"Cannot retry payment while status is '{order.status}'.", code="invalid_state"
        )
    _transition(order, OrderStatus.PAYMENT_PENDING, actor=actor)
    order.save(update_fields=["status", "updated_at"])
    return order
