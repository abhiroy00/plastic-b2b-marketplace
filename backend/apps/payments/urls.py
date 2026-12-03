from django.urls import path

from .views import (
    AdminFailPaymentView,
    AdminInvoiceDownloadView,
    AdminMarkPayoutPaidView,
    AdminPaymentListView,
    AdminPayoutListView,
    AdminPlatformSettingsView,
    ConfirmPaymentView,
    CreatePaymentOrderView,
    CustomerInvoiceDownloadView,
)

urlpatterns = [
    path("mine/orders/<uuid:pk>/create/", CreatePaymentOrderView.as_view(), name="payment-create"),
    path("mine/orders/<uuid:pk>/confirm/", ConfirmPaymentView.as_view(), name="payment-confirm"),
    path(
        "mine/orders/<uuid:pk>/invoice/",
        CustomerInvoiceDownloadView.as_view(),
        name="payment-invoice-mine",
    ),
    path("admin/", AdminPaymentListView.as_view(), name="payment-admin-list"),
    path(
        "admin/orders/<uuid:pk>/invoice/",
        AdminInvoiceDownloadView.as_view(),
        name="payment-invoice-admin",
    ),
    path(
        "admin/orders/<uuid:pk>/fail/",
        AdminFailPaymentView.as_view(),
        name="payment-admin-fail",
    ),
    path("admin/payouts/", AdminPayoutListView.as_view(), name="payout-admin-list"),
    path(
        "admin/payouts/<uuid:pk>/mark-paid/",
        AdminMarkPayoutPaidView.as_view(),
        name="payout-admin-mark-paid",
    ),
    path("admin/settings/", AdminPlatformSettingsView.as_view(), name="payment-admin-settings"),
]
