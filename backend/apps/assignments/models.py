from django.conf import settings
from django.db import models

from apps.core.models import TimeStampedModel
from apps.requirements.models import Requirement
from apps.sellers.models import SellerProfile


class AssignmentStatus(models.TextChoices):
    PENDING = "pending", "Pending seller response"
    ACCEPTED = "accepted", "Accepted"
    REJECTED = "rejected", "Rejected"


class RequirementAssignment(TimeStampedModel):
    """One seller's assignment to one requirement. A requirement may have several
    (Mode A allows 1..n eligible sellers); a seller may be assigned at most once
    to the same requirement."""

    requirement = models.ForeignKey(
        Requirement, on_delete=models.CASCADE, related_name="assignments"
    )
    seller_profile = models.ForeignKey(
        SellerProfile, on_delete=models.CASCADE, related_name="assignments"
    )
    status = models.CharField(
        max_length=10, choices=AssignmentStatus.choices, default=AssignmentStatus.PENDING
    )
    assigned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    responded_at = models.DateTimeField(null=True, blank=True)
    rejection_reason = models.CharField(max_length=500, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["requirement", "seller_profile"], name="assignment_one_per_seller"
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=AssignmentStatus.values),
                name="assignment_status_valid",
            ),
        ]
        indexes = [
            models.Index(fields=["seller_profile", "status"], name="assignment_seller_idx"),
            models.Index(fields=["requirement", "status"], name="assignment_requirement_idx"),
        ]

    def __str__(self) -> str:
        return f"{self.requirement_id} -> {self.seller_profile_id} ({self.status})"
