from django.db.models import QuerySet

from apps.organizations.models import Organization

from .models import Requirement


def requirements_for_customer(organization: Organization) -> QuerySet[Requirement]:
    """A customer's own requirements only - never another organisation's."""
    return Requirement.objects.filter(customer_organization=organization).select_related(
        "category", "grade"
    )


def requirements_for_admin() -> QuerySet[Requirement]:
    return Requirement.objects.select_related("category", "grade", "customer_organization")
