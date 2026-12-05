from django.db.models import QuerySet

from .models import Notification


def notifications_for_user(user) -> QuerySet[Notification]:
    """Every notification belongs to exactly one user - no org-level sharing,
    so this is the whole tenant-scoping story for this app."""
    if not user.is_authenticated or not user.is_active:
        return Notification.objects.none()
    return Notification.objects.filter(user=user)


def unread_count_for_user(user) -> int:
    return notifications_for_user(user).filter(is_read=False).count()
