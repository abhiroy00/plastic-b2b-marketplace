from django.urls import path

from .views import (
    AdminAssignmentListView,
    AdminAssignSellersView,
    AdminEligibleSellersView,
    MyAssignmentAcceptView,
    MyAssignmentRejectView,
    MyAssignmentsView,
)

urlpatterns = [
    path("mine/", MyAssignmentsView.as_view(), name="assignment-mine"),
    path("mine/<uuid:pk>/accept/", MyAssignmentAcceptView.as_view(), name="assignment-mine-accept"),
    path("mine/<uuid:pk>/reject/", MyAssignmentRejectView.as_view(), name="assignment-mine-reject"),
    path("admin/", AdminAssignmentListView.as_view(), name="assignment-admin-list"),
    path(
        "admin/requirements/<uuid:pk>/eligible-sellers/",
        AdminEligibleSellersView.as_view(),
        name="assignment-admin-eligible-sellers",
    ),
    path(
        "admin/requirements/<uuid:pk>/assign/",
        AdminAssignSellersView.as_view(),
        name="assignment-admin-assign",
    ),
]
