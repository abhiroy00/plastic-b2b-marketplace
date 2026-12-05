from django.urls import path

from .views import (
    AdminQuotationDetailView,
    AdminQuotationListView,
    AdminRequestRevisionView,
    AdminShareQuotationView,
    CustomerApproveQuotationView,
    CustomerQuotationDetailView,
    CustomerQuotationListView,
    CustomerRejectQuotationView,
    MyQuotationDetailView,
    MyQuotationsView,
    SubmitQuotationView,
)

urlpatterns = [
    path("mine/", MyQuotationsView.as_view(), name="quotation-mine"),
    path("mine/<uuid:pk>/", MyQuotationDetailView.as_view(), name="quotation-mine-detail"),
    path(
        "mine/assignments/<uuid:pk>/submit/",
        SubmitQuotationView.as_view(),
        name="quotation-mine-submit",
    ),
    path("admin/", AdminQuotationListView.as_view(), name="quotation-admin-list"),
    path("admin/<uuid:pk>/", AdminQuotationDetailView.as_view(), name="quotation-admin-detail"),
    path(
        "admin/<uuid:pk>/request-revision/",
        AdminRequestRevisionView.as_view(),
        name="quotation-admin-request-revision",
    ),
    path("admin/<uuid:pk>/share/", AdminShareQuotationView.as_view(), name="quotation-admin-share"),
    path("customer/", CustomerQuotationListView.as_view(), name="quotation-customer-list"),
    path(
        "customer/<uuid:pk>/",
        CustomerQuotationDetailView.as_view(),
        name="quotation-customer-detail",
    ),
    path(
        "customer/<uuid:pk>/approve/",
        CustomerApproveQuotationView.as_view(),
        name="quotation-customer-approve",
    ),
    path(
        "customer/<uuid:pk>/reject/",
        CustomerRejectQuotationView.as_view(),
        name="quotation-customer-reject",
    ),
]
