from django.urls import path

from .views import (
    AdminListingApproveView,
    AdminListingDetailView,
    AdminListingListView,
    AdminListingRejectView,
    ListingBrowseDetailView,
    ListingBrowseListView,
    MyListingActivateView,
    MyListingDeactivateView,
    MyListingDetailView,
    MyListingInventoryView,
    MyListingsView,
)

urlpatterns = [
    path("mine/", MyListingsView.as_view(), name="listing-mine"),
    path("mine/<uuid:pk>/", MyListingDetailView.as_view(), name="listing-mine-detail"),
    path("mine/<uuid:pk>/activate/", MyListingActivateView.as_view(), name="listing-mine-activate"),
    path(
        "mine/<uuid:pk>/deactivate/",
        MyListingDeactivateView.as_view(),
        name="listing-mine-deactivate",
    ),
    path(
        "mine/<uuid:pk>/inventory/", MyListingInventoryView.as_view(), name="listing-mine-inventory"
    ),
    path("admin/", AdminListingListView.as_view(), name="listing-admin-list"),
    path("admin/<uuid:pk>/", AdminListingDetailView.as_view(), name="listing-admin-detail"),
    path(
        "admin/<uuid:pk>/approve/", AdminListingApproveView.as_view(), name="listing-admin-approve"
    ),
    path("admin/<uuid:pk>/reject/", AdminListingRejectView.as_view(), name="listing-admin-reject"),
    path("", ListingBrowseListView.as_view(), name="listing-list"),
    path("<uuid:pk>/", ListingBrowseDetailView.as_view(), name="listing-detail"),
]
