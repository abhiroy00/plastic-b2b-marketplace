from django.db.models import QuerySet

from apps.accounts.models import Role

from .models import Organization


def organizations_for_user(user) -> QuerySet[Organization]:
    """Organisation-level data isolation: users only ever see organisations they belong to.

    Super Admins have platform-wide visibility. Every future org-owned queryset must be
    derived from a selector like this one, never from ``Model.objects.all()``.
    """
    if not user.is_authenticated or not user.is_active:
        return Organization.objects.none()
    if user.role == Role.SUPER_ADMIN:
        return Organization.objects.all()
    return Organization.objects.filter(memberships__user=user).distinct()
