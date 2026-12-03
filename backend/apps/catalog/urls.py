from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import (
    GradeSdsDownloadView,
    GradeTdsDownloadView,
    MaterialAttributeViewSet,
    MaterialCategoryViewSet,
    MaterialGradeViewSet,
)

router = DefaultRouter()
router.register("categories", MaterialCategoryViewSet, basename="catalog-category")
router.register("attributes", MaterialAttributeViewSet, basename="catalog-attribute")
router.register("grades", MaterialGradeViewSet, basename="catalog-grade")

urlpatterns = [
    path("grades/<uuid:pk>/tds/", GradeTdsDownloadView.as_view(), name="catalog-grade-tds"),
    path("grades/<uuid:pk>/sds/", GradeSdsDownloadView.as_view(), name="catalog-grade-sds"),
    *router.urls,
]
