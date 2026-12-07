"""Public, read-only storefront endpoints (no login required - D-13 revised 2026-12-05).

Every view here is GET-only, unauthenticated by design (so a stale session cookie can never
turn a public page into a 401), paginated, and rate-limited with its own throttle scope.
"""

from django.shortcuts import get_object_or_404
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import generics
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.catalog.models import MaterialCategory

from .selectors import (
    GRADE_ORDERINGS,
    SELLER_ORDERINGS,
    categories_dealt_in,
    category_facets,
    filter_public_grades,
    grade_rating_distribution,
    public_categories,
    public_grades,
    public_offers_for_grade,
    public_reviews_for_grade,
    top_public_sellers,
)
from .serializers import (
    CategoryFacetsSerializer,
    GradeRatingSummarySerializer,
    PublicCategorySerializer,
    PublicGradeSerializer,
    PublicOfferSerializer,
    PublicReviewSerializer,
    PublicSellerSerializer,
)

TOP_SELLERS_LIMIT = 8


class _PublicMixin:
    authentication_classes: list = []
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "storefront"
    # Filtering is done explicitly in the selectors; the global DRF filter backends
    # (search/ordering/django-filter) must not reinterpret the storefront's query params.
    filter_backends: list = []


class PublicCategoryListView(_PublicMixin, generics.ListAPIView):
    serializer_class = PublicCategorySerializer

    def get_queryset(self):
        return public_categories()


class PublicCategoryDetailView(_PublicMixin, generics.RetrieveAPIView):
    serializer_class = PublicCategorySerializer
    lookup_field = "slug"

    def get_queryset(self):
        return public_categories()


class PublicCategoryFacetsView(_PublicMixin, APIView):
    @extend_schema(responses={200: CategoryFacetsSerializer})
    def get(self, request, slug):
        category = get_object_or_404(MaterialCategory, slug=slug, is_active=True)
        return Response(CategoryFacetsSerializer(category_facets(category)).data)


_GRADE_PARAMS = [
    OpenApiParameter("category", str, description="Category slug"),
    OpenApiParameter("q", str, description="Search grade name, code, description, category"),
    OpenApiParameter("min_price", float),
    OpenApiParameter("max_price", float),
    OpenApiParameter("in_stock", bool),
    OpenApiParameter("listed", bool, description="Only grades with at least one seller"),
    OpenApiParameter("min_rating", float),
    OpenApiParameter("has_tds", bool),
    OpenApiParameter("state", str, description="Seller state"),
    OpenApiParameter("num_attr", str, description="Numeric attribute ID for a range filter"),
    OpenApiParameter("num_min", float),
    OpenApiParameter("num_max", float),
    OpenApiParameter("text_attr", str, description="Text attribute ID"),
    OpenApiParameter("text_value", str, description="Comma-separated accepted values"),
    OpenApiParameter("ordering", str, enum=list(GRADE_ORDERINGS)),
]


class PublicGradeListView(_PublicMixin, generics.ListAPIView):
    serializer_class = PublicGradeSerializer

    @extend_schema(parameters=_GRADE_PARAMS)
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        return filter_public_grades(public_grades(), self.request.query_params)


class PublicGradeDetailView(_PublicMixin, generics.RetrieveAPIView):
    serializer_class = PublicGradeSerializer

    def get_queryset(self):
        return public_grades()


class PublicGradeOffersView(_PublicMixin, generics.ListAPIView):
    serializer_class = PublicOfferSerializer

    @extend_schema(parameters=[OpenApiParameter("ordering", str, enum=list(SELLER_ORDERINGS))])
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        grade = get_object_or_404(public_grades(), pk=self.kwargs["pk"])
        return public_offers_for_grade(grade, self.request.query_params.get("ordering"))


class PublicGradeReviewsView(_PublicMixin, generics.ListAPIView):
    serializer_class = PublicReviewSerializer

    def get_queryset(self):
        grade = get_object_or_404(public_grades(), pk=self.kwargs["pk"])
        return public_reviews_for_grade(grade)


class PublicGradeRatingSummaryView(_PublicMixin, APIView):
    @extend_schema(responses={200: GradeRatingSummarySerializer})
    def get(self, request, pk):
        grade = get_object_or_404(public_grades(), pk=pk)
        data = {
            "avg_rating": grade.avg_rating,
            "review_count": grade.review_count,
            "distribution": {str(k): v for k, v in grade_rating_distribution(grade).items()},
        }
        return Response(GradeRatingSummarySerializer(data).data)


class PublicTopSellersView(_PublicMixin, APIView):
    """A bounded list (at most ``TOP_SELLERS_LIMIT``) for the home page."""

    @extend_schema(responses={200: PublicSellerSerializer(many=True)})
    def get(self, request):
        sellers = list(top_public_sellers()[:TOP_SELLERS_LIMIT])
        context = {"categories": categories_dealt_in(sellers)}
        return Response(PublicSellerSerializer(sellers, many=True, context=context).data)
