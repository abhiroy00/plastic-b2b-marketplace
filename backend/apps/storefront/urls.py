from django.urls import path

from . import views

urlpatterns = [
    path("categories/", views.PublicCategoryListView.as_view(), name="storefront-categories"),
    path(
        "categories/<slug:slug>/",
        views.PublicCategoryDetailView.as_view(),
        name="storefront-category-detail",
    ),
    path(
        "categories/<slug:slug>/facets/",
        views.PublicCategoryFacetsView.as_view(),
        name="storefront-category-facets",
    ),
    path("grades/", views.PublicGradeListView.as_view(), name="storefront-grades"),
    path("grades/<uuid:pk>/", views.PublicGradeDetailView.as_view(), name="storefront-grade"),
    path(
        "grades/<uuid:pk>/offers/",
        views.PublicGradeOffersView.as_view(),
        name="storefront-grade-offers",
    ),
    path(
        "grades/<uuid:pk>/reviews/",
        views.PublicGradeReviewsView.as_view(),
        name="storefront-grade-reviews",
    ),
    path(
        "grades/<uuid:pk>/rating-summary/",
        views.PublicGradeRatingSummaryView.as_view(),
        name="storefront-grade-rating-summary",
    ),
    path("sellers/top/", views.PublicTopSellersView.as_view(), name="storefront-top-sellers"),
]
