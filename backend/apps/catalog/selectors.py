from django.db.models import QuerySet

from .models import MaterialCategory, MaterialGrade


def categories_for_user(user) -> QuerySet[MaterialCategory]:
    """Catalog is visible to any authenticated account (D-13); never to anonymous visitors.
    Super Admin also sees inactive categories, for moderation."""
    qs = MaterialCategory.objects.all()
    if getattr(user, "role", None) != "super_admin":
        qs = qs.filter(is_active=True)
    return qs


def grades_for_user(user) -> QuerySet[MaterialGrade]:
    qs = MaterialGrade.objects.select_related("category").prefetch_related(
        "specifications__attribute"
    )
    if getattr(user, "role", None) != "super_admin":
        qs = qs.filter(is_active=True, category__is_active=True)
    return qs
