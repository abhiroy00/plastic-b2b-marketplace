from django.urls import path

from .views import (
    AdminRequirementCancelView,
    AdminRequirementDetailView,
    AdminRequirementEscalateView,
    AdminRequirementListView,
    MyRequirementCancelView,
    MyRequirementDetailView,
    MyRequirementsView,
)

urlpatterns = [
    path("mine/", MyRequirementsView.as_view(), name="requirement-mine"),
    path("mine/<uuid:pk>/", MyRequirementDetailView.as_view(), name="requirement-mine-detail"),
    path(
        "mine/<uuid:pk>/cancel/", MyRequirementCancelView.as_view(), name="requirement-mine-cancel"
    ),
    path("admin/", AdminRequirementListView.as_view(), name="requirement-admin-list"),
    path("admin/<uuid:pk>/", AdminRequirementDetailView.as_view(), name="requirement-admin-detail"),
    path(
        "admin/<uuid:pk>/cancel/",
        AdminRequirementCancelView.as_view(),
        name="requirement-admin-cancel",
    ),
    path(
        "admin/<uuid:pk>/escalate/",
        AdminRequirementEscalateView.as_view(),
        name="requirement-admin-escalate",
    ),
]
