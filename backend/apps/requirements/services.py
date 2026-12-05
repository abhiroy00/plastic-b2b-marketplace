from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.core.ids import next_year_scoped_public_id
from apps.organizations.models import Organization

from .models import (
    Requirement,
    RequirementBookingMode,
    RequirementStatus,
    RequirementStatusHistory,
)

_CANCELLABLE_STATUSES = {
    RequirementStatus.SUBMITTED,
    RequirementStatus.ASSIGNED,
    RequirementStatus.ACCEPTED,
}


def _transition(requirement: Requirement, to_status: str, *, actor=None, reason: str = "") -> None:
    RequirementStatusHistory.objects.create(
        requirement=requirement,
        from_status=requirement.status,
        to_status=to_status,
        actor=actor,
        reason=reason,
    )
    requirement.status = to_status


@transaction.atomic
def submit_requirement(
    customer_organization: Organization,
    *,
    created_by,
    data: dict,
    selected_seller_profile=None,
) -> Requirement:
    """``selected_seller_profile`` makes this a Booking Mode B submission: the
    customer picked the seller directly, so it is assigned immediately via the
    exact same assignment service Mode A's admin uses (CLAUDE.md: same
    services, no duplicated logic). If that seller turns out not to be
    eligible, the whole submission is rolled back - nothing is left half-done."""
    booking_mode = (
        RequirementBookingMode.MODE_B if selected_seller_profile else RequirementBookingMode.MODE_A
    )
    requirement = Requirement.objects.create(
        public_id=next_year_scoped_public_id("RFQ", 5),
        customer_organization=customer_organization,
        created_by=created_by,
        booking_mode=booking_mode,
        **data,
    )
    RequirementStatusHistory.objects.create(
        requirement=requirement,
        from_status="",
        to_status=RequirementStatus.SUBMITTED,
        actor=created_by,
    )
    if selected_seller_profile is not None:
        from apps.assignments.services import assign_sellers  # deferred: avoids a circular import

        assign_sellers(requirement, [selected_seller_profile], actor=created_by)
    return requirement


@transaction.atomic
def mark_assigned(requirement: Requirement, *, actor) -> Requirement:
    """Called by the assignments app once at least one seller is assigned."""
    if requirement.status in {RequirementStatus.SUBMITTED, RequirementStatus.ASSIGNED}:
        if requirement.status != RequirementStatus.ASSIGNED:
            _transition(requirement, RequirementStatus.ASSIGNED, actor=actor)
            requirement.save(update_fields=["status", "updated_at"])
        return requirement
    raise ValidationError(
        f"Requirement cannot be assigned while status is '{requirement.status}'.",
        code="invalid_state",
    )


@transaction.atomic
def mark_accepted(requirement: Requirement, *, actor) -> Requirement:
    """Called by the assignments app when a seller accepts. A no-op if another
    seller already accepted first (multiple sellers may accept in Mode A)."""
    if requirement.status == RequirementStatus.ASSIGNED:
        _transition(requirement, RequirementStatus.ACCEPTED, actor=actor)
        requirement.save(update_fields=["status", "updated_at"])
    return requirement


@transaction.atomic
def mark_all_rejected(requirement: Requirement, *, actor) -> Requirement:
    """Called by the assignments app when every current assignment has been
    rejected and none has been accepted - reverts to SUBMITTED so admin can
    reassign a different seller."""
    if requirement.status == RequirementStatus.ASSIGNED:
        _transition(requirement, RequirementStatus.SUBMITTED, actor=actor)
        requirement.save(update_fields=["status", "updated_at"])
    return requirement


@transaction.atomic
def cancel_requirement(requirement: Requirement, *, actor, reason: str) -> Requirement:
    if requirement.status not in _CANCELLABLE_STATUSES:
        raise ValidationError(
            f"Cannot cancel a requirement while status is '{requirement.status}'.",
            code="invalid_state",
        )
    _transition(requirement, RequirementStatus.CANCELLED, actor=actor, reason=reason)
    requirement.cancelled_at = timezone.now()
    requirement.cancelled_reason = reason
    requirement.save(update_fields=["status", "cancelled_at", "cancelled_reason", "updated_at"])
    return requirement


@transaction.atomic
def escalate_requirement(requirement: Requirement, *, note: str) -> Requirement:
    requirement.is_escalated = True
    requirement.escalation_note = note
    requirement.save(update_fields=["is_escalated", "escalation_note", "updated_at"])
    return requirement
