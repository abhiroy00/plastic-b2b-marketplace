from django.urls import path

from . import views

urlpatterns = [
    path("admin/kpis/", views.AdminKpisView.as_view(), name="analytics-admin-kpis"),
    path(
        "admin/reports/orders/export/",
        views.AdminOrdersExportView.as_view(),
        name="analytics-admin-orders-export",
    ),
    path("seller/kpis/", views.SellerKpisView.as_view(), name="analytics-seller-kpis"),
    path(
        "seller/reports/orders/export/",
        views.SellerOrdersExportView.as_view(),
        name="analytics-seller-orders-export",
    ),
]
