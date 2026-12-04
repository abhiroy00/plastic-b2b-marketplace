from django.conf import settings
from django.db import models

from apps.assignments.models import RequirementAssignment
from apps.core.models import TimeStampedModel


class MessageSenderRole(models.TextChoices):
    CUSTOMER = "customer", "Customer"
    SELLER = "seller", "Seller"
    ADMIN = "admin", "Super Admin"


class MessageAudience(models.TextChoices):
    """Who, besides Super Admin, may ever read this message. A customer- or
    seller-authored message always gets its own side (``CUSTOMER``/``SELLER``) -
    the server never accepts a caller-supplied audience for them. It reaches
    the other party only if Super Admin chooses to re-post it with ``SELLER``/
    ``CUSTOMER``/``BOTH``. This is the entire enforcement of "admin-mediated
    messaging" and D-05's "customer and seller never communicate directly"."""

    CUSTOMER = "customer", "Customer"
    SELLER = "seller", "Seller"
    BOTH = "both", "Both parties"
    INTERNAL = "internal", "Internal admin note"


class CommunicationThread(TimeStampedModel):
    """One thread per requirement assignment - the earliest point a customer and
    a seller are linked (Mode A and B alike), spanning RFQ response through
    quotation and order. Created lazily on first message (see ``services``)."""

    assignment = models.OneToOneField(
        RequirementAssignment, on_delete=models.CASCADE, related_name="communication_thread"
    )

    def __str__(self) -> str:
        return f"Thread for assignment {self.assignment_id}"


class Message(TimeStampedModel):
    thread = models.ForeignKey(
        CommunicationThread, on_delete=models.CASCADE, related_name="messages"
    )
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+"
    )
    sender_role = models.CharField(max_length=10, choices=MessageSenderRole.choices)
    audience = models.CharField(max_length=10, choices=MessageAudience.choices)
    body = models.CharField(max_length=2000)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(sender_role__in=MessageSenderRole.values),
                name="message_sender_role_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(audience__in=MessageAudience.values),
                name="message_audience_valid",
            ),
        ]
        indexes = [models.Index(fields=["thread", "created_at"], name="message_thread_created_idx")]
        ordering = ["created_at"]

    def __str__(self) -> str:
        return f"{self.sender_role} -> {self.audience}"
