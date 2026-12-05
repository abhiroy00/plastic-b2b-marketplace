from django.core.exceptions import ValidationError as DjangoValidationError
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import generics
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.services import AuditAction, record_audit
from apps.core.permissions import IsCustomer, IsSeller, IsSuperAdmin
from apps.orders.models import Order
from apps.orders.selectors import orders_for_customer
from apps.organizations.selectors import customer_organization_for_user
from apps.sellers.selectors import seller_organization_for_user
from apps.sellers.services import get_or_create_seller_profile

from .models import Review
from .selectors import review_for_order, reviews_for_admin, reviews_for_seller
from .serializers import (
    AdminReviewSerializer,
    CreateReviewSerializer,
    HideReviewSerializer,
    ReviewSerializer,
    SellerReviewSerializer,
)
from .services import create_review, hide_review, unhide_review


def _caller_customer_organization(user):
    organization = customer_organization_for_user(user)
    if organization is None:
        raise DRFValidationError(
            {"detail": "No customer organisation found for this account."}, code="not_found"
        )
    return organization


def _caller_seller_profile(user):
    organization = seller_organization_for_user(user)
    if organization is None:
        raise DRFValidationError(
            {"detail": "No seller organisation found for this account."}, code="not_found"
        )
    return get_or_create_seller_profile(organization)


def _owned_customer_order(user, pk) -> Order:
    return get_object_or_404(orders_for_customer(_caller_customer_organization(user)), pk=pk)


class CustomerReviewView(APIView):
    """The customer's review on their own order (own order only - 404 on
    another customer's)."""

    permission_classes = [IsCustomer]

    @extend_schema(responses={200: ReviewSerializer})
    def get(self, request, pk):
        order = _owned_customer_order(request.user, pk)
        review = review_for_order(order)
        if review is None:
            return Response(None)
        return Response(ReviewSerializer(review).data)

    @extend_schema(request=CreateReviewSerializer, responses={201: ReviewSerializer})
    def post(self, request, pk):
        order = _owned_customer_order(request.user, pk)
        serializer = CreateReviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            review = create_review(order, actor=request.user, **serializer.validated_data)
        except DjangoValidationError as exc:
            raise DRFValidationError({"detail": exc.messages}, code="invalid_state") from exc
        return Response(ReviewSerializer(review).data, status=201)


class SellerReviewListView(generics.ListAPIView):
    """Visible reviews on the seller's own orders."""

    permission_classes = [IsSeller]
    serializer_class = SellerReviewSerializer
    ordering = ["-created_at"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Review.objects.none()
        return reviews_for_seller(_caller_seller_profile(self.request.user))


class AdminReviewListView(generics.ListAPIView):
    permission_classes = [IsSuperAdmin]
    serializer_class = AdminReviewSerializer
    filterset_fields = ["is_hidden"]
    ordering_fields = ["created_at"]
    ordering = ["-created_at"]
    queryset = reviews_for_admin()


class AdminHideReviewView(APIView):
    permission_classes = [IsSuperAdmin]

    @extend_schema(request=HideReviewSerializer, responses={200: AdminReviewSerializer})
    def post(self, request, pk):
        review = get_object_or_404(reviews_for_admin(), pk=pk)
        serializer = HideReviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        review = hide_review(review, actor=request.user, reason=serializer.validated_data["reason"])
        record_audit(
            AuditAction.REVIEW_HIDDEN,
            actor=request.user,
            target_type="review",
            target_id=str(review.id),
            request=request,
        )
        return Response(AdminReviewSerializer(review).data)


class AdminUnhideReviewView(APIView):
    permission_classes = [IsSuperAdmin]

    @extend_schema(request=None, responses={200: AdminReviewSerializer})
    def post(self, request, pk):
        review = get_object_or_404(reviews_for_admin(), pk=pk)
        review = unhide_review(review, actor=request.user)
        record_audit(
            AuditAction.REVIEW_UNHIDDEN,
            actor=request.user,
            target_type="review",
            target_id=str(review.id),
            request=request,
        )
        return Response(AdminReviewSerializer(review).data)
