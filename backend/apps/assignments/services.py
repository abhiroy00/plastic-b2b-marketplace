from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.requirements import services as requirement_services
from apps.requirements.models import Requirement, RequirementStatus
from apps.sellers.models import SellerProfile, SellerVerificationStatus

from .models import AssignmentStatus, RequirementAssignment
from .selectors import seller_matches_requirement

_ASSIGNABLE_REQUIREMENT_STATUSES = {RequirementStatus.SUBMITTED, RequirementStatus.ASSIGNED}


@transaction.atomic
def assign_sellers(
    requirement: Requirement, seller_profiles: list[SellerProfile], *, actor
) -> list[RequirementAssignment]:
    if requirement.status not in _ASSIGNABLE_REQUIREMENT_STATUSES:
        raise ValidationError(
            f"Requirement cannot be assigned while status is '{requirement.status}'.",
            code="invalid_state",
        )
    if not seller_profiles:
        raise ValidationError("At least one seller must be selected.", code="no_sellers")

    created = []
    for seller_profile in seller_profiles:
        if seller_profile.status != SellerVerificationStatus.APPROVED:
            raise ValidationError(
                "Only an approved, verified seller may be assigned.", code="seller_not_approved"
            )
        if not seller_matches_requirement(requirement, seller_profile):
            raise ValidationError(
                "This seller has no approved, active listing matching the requirement.",
                code="seller_not_eligible",
            )
        if RequirementAssignment.objects.filter(
            requirement=requirement, seller_profile=seller_profile
        ).exists():
            raise ValidationError(
                "This seller is already assigned to this requirement.", code="already_assigned"
            )
        created.append(
            RequirementAssignment.objects.create(
                requirement=requirement, seller_profile=seller_profile, assigned_by=actor
            )
        )
    requirement_services.mark_assigned(requirement, actor=actor)

    from apps.notifications.models import NotificationType
    from apps.notifications.services import notify
    from apps.organizations.selectors import organization_owner

    for assignment in created:
        notify(
            organization_owner(assignment.seller_profile.organization),
            notif_type=NotificationType.REQUIREMENT_ASSIGNED,
            title="New requirement assigned",
            body=f"Requirement {requirement.public_id} has been assigned to you for response.",
        )
    return created


@transaction.atomic
def accept_assignment(assignment: RequirementAssignment, *, actor) -> RequirementAssignment:
    if assignment.status != AssignmentStatus.PENDING:
        raise ValidationError(
            f"Cannot accept an assignment while status is '{assignment.status}'.",
            code="invalid_state",
        )
    assignment.status = AssignmentStatus.ACCEPTED
    assignment.responded_at = timezone.now()
    assignment.save(update_fields=["status", "responded_at", "updated_at"])
    requirement_services.mark_accepted(assignment.requirement, actor=actor)
    return assignment


@transaction.atomic
def reject_assignment(
    assignment: RequirementAssignment, *, actor, reason: str
) -> RequirementAssignment:
    if assignment.status != AssignmentStatus.PENDING:
        raise ValidationError(
            f"Cannot reject an assignment while status is '{assignment.status}'.",
            code="invalid_state",
        )
    assignment.status = AssignmentStatus.REJECTED
    assignment.responded_at = timezone.now()
    assignment.rejection_reason = reason
    assignment.save(update_fields=["status", "responded_at", "rejection_reason", "updated_at"])

    requirement = assignment.requirement
    remaining_active = (
        requirement.assignments.exclude(pk=assignment.pk)
        .exclude(status=AssignmentStatus.REJECTED)
        .exists()
    )
    if not remaining_active:
        requirement_services.mark_all_rejected(requirement, actor=actor)
    return assignment
