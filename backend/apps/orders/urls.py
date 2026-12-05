from django.urls import path

from .views import (
    AdminCancelOrderView,
    AdminConfirmPaymentView,
    AdminFailPaymentView,
    AdminOrderDetailView,
    AdminOrderListView,
    AdminRetryPaymentView,
    CustomerCancelOrderView,
    CustomerOrderDetailView,
    CustomerOrderListView,
    SellerOrderDetailView,
    SellerOrderListView,
)

urlpatterns = [
    path("mine/", CustomerOrderListView.as_view(), name="order-customer-list"),
    path("mine/<uuid:pk>/", CustomerOrderDetailView.as_view(), name="order-customer-detail"),
    path(
        "mine/<uuid:pk>/cancel/",
        CustomerCancelOrderView.as_view(),
        name="order-customer-cancel",
    ),
    path("seller/", SellerOrderListView.as_view(), name="order-seller-list"),
    path("seller/<uuid:pk>/", SellerOrderDetailView.as_view(), name="order-seller-detail"),
    path("admin/", AdminOrderListView.as_view(), name="order-admin-list"),
    path("admin/<uuid:pk>/", AdminOrderDetailView.as_view(), name="order-admin-detail"),
    path("admin/<uuid:pk>/cancel/", AdminCancelOrderView.as_view(), name="order-admin-cancel"),
    path(
        "admin/<uuid:pk>/confirm-payment/",
        AdminConfirmPaymentView.as_view(),
        name="order-admin-confirm-payment",
    ),
    path(
        "admin/<uuid:pk>/fail-payment/",
        AdminFailPaymentView.as_view(),
        name="order-admin-fail-payment",
    ),
    path(
        "admin/<uuid:pk>/retry-payment/",
        AdminRetryPaymentView.as_view(),
        name="order-admin-retry-payment",
    ),
]
