from datetime import timedelta

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.assignments.models import AssignmentStatus, RequirementAssignment
from apps.core.ids import next_year_scoped_public_id

from .models import DEFAULT_VALIDITY_DAYS, Quotation, QuotationStatus, QuotationStatusHistory

_RESUBMITTABLE_STATUSES = {QuotationStatus.REVISION_REQUESTED}


def _validate_listing(assignment: RequirementAssignment, listing) -> None:
    if listing.seller_profile_id != assignment.seller_profile_id:
        raise ValidationError(
            "This listing does not belong to the assigned seller.", code="listing_mismatch"
        )
    requirement = assignment.requirement
    if requirement.grade_id:
        matches = listing.grade_id == requirement.grade_id
    else:
        matches = listing.grade.category_id == requirement.category_id
    if not matches:
        raise ValidationError(
            "This listing does not match the requirement's grade/category.",
            code="listing_mismatch",
        )


def _transition(quotation: Quotation, to_status: str, *, actor=None, reason: str = "") -> None:
    QuotationStatusHistory.objects.create(
        quotation=quotation,
        from_status=quotation.status,
        to_status=to_status,
        version=quotation.version,
        actor=actor,
        reason=reason,
    )
    quotation.status = to_status


@transaction.atomic
def submit_quotation(assignment: RequirementAssignment, *, data: dict, actor) -> Quotation:
    """First submission or resubmission after a requested revision - never a
    duplicate quote for the same assignment (one row, versioned)."""
    if assignment.status != AssignmentStatus.ACCEPTED:
        raise ValidationError(
            "Only an accepted assignment may be quoted.", code="assignment_not_accepted"
        )
    _validate_listing(assignment, data["listing"])

    existing = Quotation.objects.filter(assignment=assignment).first()
    if existing is None:
        quotation = Quotation.objects.create(
            public_id=next_year_scoped_public_id("QT", 5),
            assignment=assignment,
            **data,
        )
        QuotationStatusHistory.objects.create(
            quotation=quotation,
            from_status="",
            to_status=QuotationStatus.SUBMITTED,
            version=1,
            actor=actor,
        )
        return quotation

    if existing.status not in _RESUBMITTABLE_STATUSES:
        raise ValidationError(
            f"Cannot resubmit a quotation while status is '{existing.status}'.",
            code="invalid_state",
        )
    for field, value in data.items():
        setattr(existing, field, value)
    existing.version += 1
    existing.revision_note = ""
    _transition(existing, QuotationStatus.SUBMITTED, actor=actor)
    existing.save(
        update_fields=[
            *data.keys(),
            "version",
            "revision_note",
            "status",
            "updated_at",
        ]
    )
    return existing


@transaction.atomic
def request_revision(quotation: Quotation, *, actor, note: str) -> Quotation:
    if quotation.status != QuotationStatus.SUBMITTED:
        raise ValidationError(
            f"Cannot request a revision while status is '{quotation.status}'.",
            code="invalid_state",
        )
    quotation.revision_note = note
    _transition(quotation, QuotationStatus.REVISION_REQUESTED, actor=actor, reason=note)
    quotation.save(update_fields=["status", "revision_note", "updated_at"])
    return quotation


@transaction.atomic
def share_quotation(quotation: Quotation, *, actor) -> Quotation:
    if quotation.status != QuotationStatus.SUBMITTED:
        raise ValidationError(
            f"Cannot share a quotation while status is '{quotation.status}'.",
            code="invalid_state",
        )
    now = timezone.now()
    quotation.shared_at = now
    quotation.expires_at = now + timedelta(days=DEFAULT_VALIDITY_DAYS)
    _transition(quotation, QuotationStatus.SHARED, actor=actor)
    quotation.save(update_fields=["status", "shared_at", "expires_at", "updated_at"])

    from apps.notifications.models import NotificationType
    from apps.notifications.services import notify
    from apps.organizations.selectors import organization_owner

    notify(
        organization_owner(quotation.requirement.customer_organization),
        notif_type=NotificationType.QUOTATION_SHARED,
        title="Quotation shared",
        body=(
            f"A quotation for requirement {quotation.requirement.public_id} is "
            "ready for your review."
        ),
    )
    return quotation


@transaction.atomic
def approve_quotation(quotation: Quotation, *, actor) -> Quotation:
    if quotation.status != QuotationStatus.SHARED:
        raise ValidationError(
            f"Cannot approve a quotation while status is '{quotation.status}'.",
            code="invalid_state",
        )
    if quotation.expires_at is not None and quotation.expires_at <= timezone.now():
        # Left as `shared` here - the actual transition to `expired` is the sole
        # responsibility of expire_quotation()/the Celery Beat job, so it is not
        # performed inside this (about to be rolled back) exception path.
        raise ValidationError("This quotation has expired.", code="expired")
    quotation.responded_at = timezone.now()
    _transition(quotation, QuotationStatus.APPROVED, actor=actor)
    quotation.save(update_fields=["status", "responded_at", "updated_at"])

    from apps.orders.services import confirm_order_from_quotation

    confirm_order_from_quotation(quotation, actor=actor)
    return quotation


@transaction.atomic
def reject_quotation(quotation: Quotation, *, actor, reason: str) -> Quotation:
    if quotation.status != QuotationStatus.SHARED:
        raise ValidationError(
            f"Cannot reject a quotation while status is '{quotation.status}'.",
            code="invalid_state",
        )
    quotation.responded_at = timezone.now()
    quotation.rejection_reason = reason
    _transition(quotation, QuotationStatus.REJECTED, actor=actor, reason=reason)
    quotation.save(update_fields=["status", "responded_at", "rejection_reason", "updated_at"])
    return quotation


@transaction.atomic
def expire_quotation(quotation: Quotation) -> Quotation:
    """Idempotent: a no-op if the quotation is no longer ``shared`` (e.g. the
    customer responded in the same window the Celery Beat job ran)."""
    if quotation.status != QuotationStatus.SHARED:
        return quotation
    _transition(quotation, QuotationStatus.EXPIRED, actor=None)
    quotation.save(update_fields=["status", "updated_at"])
    return quotation


def expire_due_quotations() -> int:
    """Called by Celery Beat (D-08: fixed 7-day validity). Returns the count expired."""
    due = Quotation.objects.filter(status=QuotationStatus.SHARED, expires_at__lte=timezone.now())
    count = 0
    for quotation in due:
        expire_quotation(quotation)
        count += 1
    return count
