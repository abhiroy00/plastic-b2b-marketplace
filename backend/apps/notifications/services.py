from django.db import transaction
from django.utils import timezone

from .models import Notification
from .tasks import send_notification_email


@transaction.atomic
def notify(user, *, notif_type: str, title: str, body: str, link: str = "") -> Notification | None:
    """Create the in-app row and fire the (dev-only, D-16) email alongside it.

    ``user`` may be ``None`` (e.g. an organisation with no resolvable owner) -
    callers are never required to guard this themselves."""
    if user is None:
        return None
    notification = Notification.objects.create(
        user=user, notif_type=notif_type, title=title, body=body, link=link
    )
    if user.email:
        send_notification_email.delay(user.email, title, body)
    return notification


def mark_read(notification: Notification) -> Notification:
    if notification.is_read:
        return notification
    notification.is_read = True
    notification.read_at = timezone.now()
    notification.save(update_fields=["is_read", "read_at", "updated_at"])
    return notification


def mark_all_read(user) -> int:
    return Notification.objects.filter(user=user, is_read=False).update(
        is_read=True, read_at=timezone.now()
    )
