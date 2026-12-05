from django.urls import path

from .views import (
    AdminComplaintListView,
    AdminMarkInReviewView,
    AdminRejectComplaintView,
    AdminResolveComplaintView,
    CustomerComplaintListView,
    CustomerRaiseComplaintView,
    SellerComplaintListView,
    SellerRaiseComplaintView,
)

urlpatterns = [
    path("mine/", CustomerComplaintListView.as_view(), name="complaint-mine-list"),
    path(
        "mine/orders/<uuid:pk>/raise/",
        CustomerRaiseComplaintView.as_view(),
        name="complaint-mine-raise",
    ),
    path("seller/", SellerComplaintListView.as_view(), name="complaint-seller-list"),
    path(
        "seller/orders/<uuid:pk>/raise/",
        SellerRaiseComplaintView.as_view(),
        name="complaint-seller-raise",
    ),
    path("admin/", AdminComplaintListView.as_view(), name="complaint-admin-list"),
    path(
        "admin/<uuid:pk>/mark-in-review/",
        AdminMarkInReviewView.as_view(),
        name="complaint-admin-mark-in-review",
    ),
    path(
        "admin/<uuid:pk>/resolve/",
        AdminResolveComplaintView.as_view(),
        name="complaint-admin-resolve",
    ),
    path(
        "admin/<uuid:pk>/reject/", AdminRejectComplaintView.as_view(), name="complaint-admin-reject"
    ),
]
