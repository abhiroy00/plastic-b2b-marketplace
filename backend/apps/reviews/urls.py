from django.urls import path

from .views import (
    AdminHideReviewView,
    AdminReviewListView,
    AdminUnhideReviewView,
    CustomerReviewView,
    SellerReviewListView,
)

urlpatterns = [
    path("mine/orders/<uuid:pk>/", CustomerReviewView.as_view(), name="review-mine"),
    path("seller/", SellerReviewListView.as_view(), name="review-seller-list"),
    path("admin/", AdminReviewListView.as_view(), name="review-admin-list"),
    path("admin/<uuid:pk>/hide/", AdminHideReviewView.as_view(), name="review-admin-hide"),
    path("admin/<uuid:pk>/unhide/", AdminUnhideReviewView.as_view(), name="review-admin-unhide"),
]
