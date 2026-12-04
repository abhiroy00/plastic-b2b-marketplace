from django.db.models import QuerySet

from apps.assignments.models import RequirementAssignment

from .models import CommunicationThread, Message, MessageAudience


def thread_for_assignment(assignment: RequirementAssignment) -> CommunicationThread | None:
    return CommunicationThread.objects.filter(assignment=assignment).first()


def messages_visible_to_customer(thread: CommunicationThread) -> QuerySet[Message]:
    """A customer-authored message is always ``audience=customer`` (forced at
    creation), so this single filter also returns the customer's own prior
    messages without any extra condition."""
    return thread.messages.filter(audience__in=[MessageAudience.CUSTOMER, MessageAudience.BOTH])


def messages_visible_to_seller(thread: CommunicationThread) -> QuerySet[Message]:
    return thread.messages.filter(audience__in=[MessageAudience.SELLER, MessageAudience.BOTH])


def messages_for_admin(thread: CommunicationThread) -> QuerySet[Message]:
    """Super Admin sees every message, including internal notes and whichever
    side a relay has not yet been sent to - the whole point of being the
    mediator."""
    return thread.messages.all()


def threads_for_admin() -> QuerySet[CommunicationThread]:
    return CommunicationThread.objects.select_related(
        "assignment__requirement",
        "assignment__seller_profile__organization",
    ).prefetch_related("messages")
