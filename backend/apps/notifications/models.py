from django.conf import settings
from django.db import models

from apps.core.models import TimeStampedModel


class NotificationType(models.TextChoices):
    """One entry per "key status change" wired in Phase 11 (D-16) - not every
    audit-logged action, only the main state-machine transitions a party needs
    to act on or track."""

    REQUIREMENT_ASSIGNED = "requirement_assigned", "Requirement assigned"
    QUOTATION_SHARED = "quotation_shared", "Quotation shared"
    ORDER_CONFIRMED = "order_confirmed", "Order confirmed"
    ORDER_PAYMENT_FAILED = "order_payment_failed", "Order payment failed"
    ORDER_DISPATCHED = "order_dispatched", "Order dispatched"
    ORDER_DELIVERED = "order_delivered", "Order delivered"
    ORDER_COMPLETED = "order_completed", "Order completed"


class Notification(TimeStampedModel):
    """In-app notification row. ``title``/``body`` never carry a phone, email or
    other contact detail (D-05) - only organisation names, public IDs and
    status text, same discipline as every other audience-facing serializer."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications"
    )
    notif_type = models.CharField(max_length=30, choices=NotificationType.choices)
    title = models.CharField(max_length=200)
    body = models.CharField(max_length=500)
    link = models.CharField(max_length=200, blank=True)
    is_read = models.BooleanField(default=False)
    read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(notif_type__in=NotificationType.values),
                name="notification_type_valid",
            )
        ]
        indexes = [
            models.Index(fields=["user", "-created_at"], name="notif_user_created_idx"),
            models.Index(fields=["user", "is_read"], name="notif_user_unread_idx"),
        ]
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.notif_type} -> {self.user_id}"
