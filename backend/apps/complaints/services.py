from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.core.ids import next_year_scoped_public_id
from apps.orders.models import Order, OrderStatus

from .models import Complaint, ComplaintRaisedBy, ComplaintStatus

_RAISABLE_STATUSES = {OrderStatus.DELIVERED, OrderStatus.COMPLETED}
_RESOLVABLE_STATUSES = {ComplaintStatus.OPEN, ComplaintStatus.IN_REVIEW}


@transaction.atomic
def raise_complaint(order: Order, *, actor, raised_by_role: str, description: str) -> Complaint:
    """D-14: a complaint/dispute may only be raised once the order has
    reached ``delivered`` or ``completed`` - the point at which there is an
    actual fulfilment outcome to dispute."""
    if order.status not in _RAISABLE_STATUSES:
        raise ValidationError(
            f"Cannot raise a complaint while order status is '{order.status}'.",
            code="invalid_state",
        )
    return Complaint.objects.create(
        public_id=next_year_scoped_public_id("CMP", 5),
        order=order,
        raised_by=actor,
        raised_by_role=raised_by_role,
        description=description,
    )


def raise_customer_complaint(order: Order, *, actor, description: str) -> Complaint:
    return raise_complaint(
        order, actor=actor, raised_by_role=ComplaintRaisedBy.CUSTOMER, description=description
    )


def raise_seller_complaint(order: Order, *, actor, description: str) -> Complaint:
    return raise_complaint(
        order, actor=actor, raised_by_role=ComplaintRaisedBy.SELLER, description=description
    )


def _transition(
    complaint: Complaint, *, actor, status: str, resolution_note: str = ""
) -> Complaint:
    if complaint.status not in _RESOLVABLE_STATUSES:
        raise ValidationError(
            f"Cannot update a complaint while status is '{complaint.status}'.",
            code="invalid_state",
        )
    complaint.status = status
    if status in {ComplaintStatus.RESOLVED, ComplaintStatus.REJECTED}:
        complaint.resolution_note = resolution_note
        complaint.resolved_by = actor
        complaint.resolved_at = timezone.now()
        complaint.save(
            update_fields=["status", "resolution_note", "resolved_by", "resolved_at", "updated_at"]
        )
    else:
        complaint.save(update_fields=["status", "updated_at"])
    return complaint


def mark_in_review(complaint: Complaint, *, actor) -> Complaint:
    if complaint.status != ComplaintStatus.OPEN:
        raise ValidationError(
            f"Cannot mark in review while status is '{complaint.status}'.", code="invalid_state"
        )
    return _transition(complaint, actor=actor, status=ComplaintStatus.IN_REVIEW)


def resolve_complaint(complaint: Complaint, *, actor, resolution_note: str) -> Complaint:
    return _transition(
        complaint, actor=actor, status=ComplaintStatus.RESOLVED, resolution_note=resolution_note
    )


def reject_complaint(complaint: Complaint, *, actor, resolution_note: str) -> Complaint:
    return _transition(
        complaint, actor=actor, status=ComplaintStatus.REJECTED, resolution_note=resolution_note
    )
