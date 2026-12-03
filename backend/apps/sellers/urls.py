from django.urls import path

from .views import (
    AdminKycDocumentDownloadView,
    AdminSellerApproveView,
    AdminSellerProfileDetailView,
    AdminSellerProfileListView,
    AdminSellerReinstateView,
    AdminSellerRejectView,
    AdminSellerRequestResubmissionView,
    AdminSellerSuspendView,
    SellerDocumentUploadView,
    SellerMeProfileView,
)

urlpatterns = [
    path("me/", SellerMeProfileView.as_view(), name="seller-me"),
    path("me/documents/", SellerDocumentUploadView.as_view(), name="seller-me-documents"),
    path("admin/", AdminSellerProfileListView.as_view(), name="seller-admin-list"),
    path("admin/<uuid:pk>/", AdminSellerProfileDetailView.as_view(), name="seller-admin-detail"),
    path(
        "admin/<uuid:pk>/documents/<uuid:document_id>/download/",
        AdminKycDocumentDownloadView.as_view(),
        name="seller-admin-document-download",
    ),
    path("admin/<uuid:pk>/approve/", AdminSellerApproveView.as_view(), name="seller-admin-approve"),
    path("admin/<uuid:pk>/reject/", AdminSellerRejectView.as_view(), name="seller-admin-reject"),
    path(
        "admin/<uuid:pk>/request-resubmission/",
        AdminSellerRequestResubmissionView.as_view(),
        name="seller-admin-request-resubmission",
    ),
    path("admin/<uuid:pk>/suspend/", AdminSellerSuspendView.as_view(), name="seller-admin-suspend"),
    path(
        "admin/<uuid:pk>/reinstate/",
        AdminSellerReinstateView.as_view(),
        name="seller-admin-reinstate",
    ),
]
