from django.contrib import admin

from .models import User


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    """Technical administration only. Business user management lives in the React Admin Portal."""

    list_display = ("public_id", "role", "is_active", "created_at")
    list_filter = ("role", "is_active")
    search_fields = ("public_id",)
    exclude = ("password", "email", "full_name", "user_permissions", "groups")
    readonly_fields = ("public_id", "last_login", "created_at", "updated_at")
