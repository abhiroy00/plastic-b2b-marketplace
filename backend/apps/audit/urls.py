from django.urls import path

from . import views

urlpatterns = [
    path("admin/", views.AdminAuditLogListView.as_view(), name="audit-admin-list"),
]
