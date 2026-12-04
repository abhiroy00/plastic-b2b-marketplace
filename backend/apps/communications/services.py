from django.db import transaction

from apps.assignments.models import RequirementAssignment

from .models import CommunicationThread, Message, MessageAudience, MessageSenderRole


def get_or_create_thread(assignment: RequirementAssignment) -> CommunicationThread:
    thread, _ = CommunicationThread.objects.get_or_create(assignment=assignment)
    return thread


@transaction.atomic
def post_customer_message(assignment: RequirementAssignment, *, actor, body: str) -> Message:
    thread = get_or_create_thread(assignment)
    return Message.objects.create(
        thread=thread,
        sender=actor,
        sender_role=MessageSenderRole.CUSTOMER,
        audience=MessageAudience.CUSTOMER,
        body=body,
    )


@transaction.atomic
def post_seller_message(assignment: RequirementAssignment, *, actor, body: str) -> Message:
    thread = get_or_create_thread(assignment)
    return Message.objects.create(
        thread=thread,
        sender=actor,
        sender_role=MessageSenderRole.SELLER,
        audience=MessageAudience.SELLER,
        body=body,
    )


@transaction.atomic
def post_admin_message(
    assignment: RequirementAssignment, *, actor, body: str, audience: str
) -> Message:
    """The only way a message ever reaches the other party: Super Admin reads
    both sides (``selectors.messages_for_admin``) and decides, message by
    message, what - if anything - to relay, and to whom."""
    thread = get_or_create_thread(assignment)
    return Message.objects.create(
        thread=thread,
        sender=actor,
        sender_role=MessageSenderRole.ADMIN,
        audience=audience,
        body=body,
    )
