from django.urls import path

from .views import (
    AdminMessageListView,
    AdminThreadListView,
    CustomerMessageListView,
    SellerMessageListView,
)

urlpatterns = [
    path(
        "mine/assignments/<uuid:pk>/messages/",
        CustomerMessageListView.as_view(),
        name="communications-mine-messages",
    ),
    path(
        "seller/assignments/<uuid:pk>/messages/",
        SellerMessageListView.as_view(),
        name="communications-seller-messages",
    ),
    path("admin/", AdminThreadListView.as_view(), name="communications-admin-threads"),
    path(
        "admin/assignments/<uuid:pk>/messages/",
        AdminMessageListView.as_view(),
        name="communications-admin-messages",
    ),
]
