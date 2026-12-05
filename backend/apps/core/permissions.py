from django.conf import settings
from rest_framework.permissions import SAFE_METHODS, BasePermission

from apps.accounts.models import Role


class _RolePermission(BasePermission):
    role: str = ""

    def has_permission(self, request, view) -> bool:
        user = request.user
        return bool(user and user.is_authenticated and user.is_active and user.role == self.role)


class IsCustomer(_RolePermission):
    role = Role.CUSTOMER


class IsSeller(_RolePermission):
    role = Role.SELLER


class IsSuperAdmin(_RolePermission):
    role = Role.SUPER_ADMIN


class IsAuthenticatedReadSuperAdminWrite(BasePermission):
    """Catalog-style reference data: any signed-in account may read, only Super Admin may write.

    Catalog browsing is never available to anonymous visitors (D-13: a signed-in
    account is required for any catalog or listing endpoint)."""

    def has_permission(self, request, view) -> bool:
        user = request.user
        if not (user and user.is_authenticated and user.is_active):
            return False
        if request.method in SAFE_METHODS:
            return True
        return user.role == Role.SUPER_ADMIN


class DocsAccess(BasePermission):
    """API docs are public only in development; otherwise Super Admin only."""

    def has_permission(self, request, view) -> bool:
        if settings.API_DOCS_PUBLIC:
            return True
        return IsSuperAdmin().has_permission(request, view)
