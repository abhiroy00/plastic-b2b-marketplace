from django.db import models

from apps.core.models import TimeStampedModel
from apps.orders.models import Order


class Review(TimeStampedModel):
    """One verified review per completed order (D-14: verified only, auto-
    published - visible the moment it's created, not pending admin approval).
    Super Admin may hide an inappropriate review afterwards (``is_hidden``);
    this never deletes it, matching the append-only/auditable spirit used
    elsewhere in the project."""

    order = models.OneToOneField(Order, on_delete=models.CASCADE, related_name="review")
    rating = models.PositiveSmallIntegerField()
    comment = models.CharField(max_length=1000, blank=True)
    is_hidden = models.BooleanField(default=False)
    hidden_reason = models.CharField(max_length=500, blank=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(rating__gte=1) & models.Q(rating__lte=5),
                name="review_rating_1_to_5",
            )
        ]
        indexes = [models.Index(fields=["is_hidden", "-created_at"], name="review_hidden_idx")]

    def __str__(self) -> str:
        return f"Review for {self.order_id} ({self.rating}/5)"
