from django.core.exceptions import ValidationError as DjangoValidationError
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import generics, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.services import AuditAction, record_audit
from apps.core.permissions import IsAuthenticatedReadSuperAdminWrite, IsSeller, IsSuperAdmin
from apps.sellers.selectors import seller_organization_for_user
from apps.sellers.services import get_or_create_seller_profile

from .filters import ListingFilter
from .models import SellerListing
from .selectors import listings_for_admin, listings_for_catalog, listings_for_seller
from .serializers import (
    AdjustInventorySerializer,
    AdminListingSerializer,
    CreateListingSerializer,
    InventoryTransactionSerializer,
    ListingBrowseSerializer,
    ListingReasonActionSerializer,
    SellerListingSerializer,
    UpdateListingSerializer,
)
from .services import (
    adjust_inventory,
    approve_listing,
    create_listing,
    reject_listing,
    set_listing_active,
    update_listing,
)


def _caller_seller_profile(user):
    organization = seller_organization_for_user(user)
    if organization is None:
        raise DRFValidationError(
            {"detail": "No seller organisation found for this account."}, code="not_found"
        )
    return get_or_create_seller_profile(organization)


class ListingBrowseListView(generics.ListAPIView):
    """Catalog search for any signed-in account (D-13): approved, active listings only."""

    serializer_class = ListingBrowseSerializer
    permission_classes = [IsAuthenticatedReadSuperAdminWrite]
    filterset_class = ListingFilter
    search_fields = ["grade__name", "grade__code"]
    ordering_fields = ["price_per_kg", "created_at"]
    ordering = ["-created_at"]
    queryset = listings_for_catalog()


class ListingBrowseDetailView(generics.RetrieveAPIView):
    serializer_class = ListingBrowseSerializer
    permission_classes = [IsAuthenticatedReadSuperAdminWrite]
    queryset = listings_for_catalog()


class MyListingsView(APIView):
    """The seller's own listings (any status) and creation of a new one."""

    permission_classes = [IsSeller]

    @extend_schema(responses={200: SellerListingSerializer(many=True)})
    def get(self, request):
        profile = _caller_seller_profile(request.user)
        listings = listings_for_seller(profile)
        return Response(SellerListingSerializer(listings, many=True).data)

    @extend_schema(request=CreateListingSerializer, responses={201: SellerListingSerializer})
    def post(self, request):
        profile = _caller_seller_profile(request.user)
        serializer = CreateListingSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            listing = create_listing(profile, serializer.validated_data)
        except DjangoValidationError as exc:
            raise DRFValidationError({"detail": exc.messages}, code=exc.code or "invalid") from exc
        record_audit(
            AuditAction.LISTING_CREATED,
            actor=request.user,
            target_type="seller_listing",
            target_id=str(listing.id),
            request=request,
        )
        return Response(SellerListingSerializer(listing).data, status=status.HTTP_201_CREATED)


def _owned_listing(user, pk) -> SellerListing:
    profile = _caller_seller_profile(user)
    listing = get_object_or_404(SellerListing, pk=pk)
    if listing.seller_profile_id != profile.id:
        raise PermissionDenied("You do not own this listing.")
    return listing


class MyListingDetailView(APIView):
    permission_classes = [IsSeller]

    @extend_schema(responses={200: SellerListingSerializer})
    def get(self, request, pk):
        return Response(SellerListingSerializer(_owned_listing(request.user, pk)).data)

    @extend_schema(request=UpdateListingSerializer, responses={200: SellerListingSerializer})
    def patch(self, request, pk):
        listing = _owned_listing(request.user, pk)
        serializer = UpdateListingSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        listing = update_listing(listing, serializer.validated_data)
        record_audit(
            AuditAction.LISTING_UPDATED,
            actor=request.user,
            target_type="seller_listing",
            target_id=str(listing.id),
            request=request,
        )
        return Response(SellerListingSerializer(listing).data)


class MyListingActiveView(APIView):
    permission_classes = [IsSeller]

    @extend_schema(request=None, responses={200: SellerListingSerializer})
    def post(self, request, pk, is_active: bool):
        listing = _owned_listing(request.user, pk)
        try:
            listing = set_listing_active(listing, is_active=is_active)
        except DjangoValidationError as exc:
            raise DRFValidationError({"detail": exc.messages}, code="invalid_state") from exc
        record_audit(
            AuditAction.LISTING_ACTIVATED if is_active else AuditAction.LISTING_DEACTIVATED,
            actor=request.user,
            target_type="seller_listing",
            target_id=str(listing.id),
            request=request,
        )
        return Response(SellerListingSerializer(listing).data)


class MyListingActivateView(MyListingActiveView):
    @extend_schema(request=None, responses={200: SellerListingSerializer})
    def post(self, request, pk):
        return super().post(request, pk, is_active=True)


class MyListingDeactivateView(MyListingActiveView):
    @extend_schema(request=None, responses={200: SellerListingSerializer})
    def post(self, request, pk):
        return super().post(request, pk, is_active=False)


class MyListingInventoryView(APIView):
    """Stock ledger for one of the seller's own listings."""

    permission_classes = [IsSeller]

    @extend_schema(responses={200: InventoryTransactionSerializer(many=True)})
    def get(self, request, pk):
        listing = _owned_listing(request.user, pk)
        transactions = listing.inventory.transactions.all()
        return Response(InventoryTransactionSerializer(transactions, many=True).data)

    @extend_schema(request=AdjustInventorySerializer, responses={201: SellerListingSerializer})
    def post(self, request, pk):
        listing = _owned_listing(request.user, pk)
        serializer = AdjustInventorySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            adjust_inventory(
                listing,
                change_kg=serializer.validated_data["change_kg"],
                transaction_type=serializer.validated_data["transaction_type"],
                note=serializer.validated_data.get("note", ""),
                actor=request.user,
            )
        except DjangoValidationError as exc:
            raise DRFValidationError({"detail": exc.messages}, code="negative_stock") from exc
        record_audit(
            AuditAction.INVENTORY_ADJUSTED,
            actor=request.user,
            target_type="seller_listing",
            target_id=str(listing.id),
            metadata={"change_kg": str(serializer.validated_data["change_kg"])},
            request=request,
        )
        listing.refresh_from_db()
        return Response(SellerListingSerializer(listing).data, status=status.HTTP_201_CREATED)


class AdminListingListView(generics.ListAPIView):
    permission_classes = [IsSuperAdmin]
    serializer_class = AdminListingSerializer
    filterset_fields = ["status", "is_active"]
    ordering_fields = ["created_at"]
    ordering = ["-created_at"]
    queryset = listings_for_admin()


class AdminListingDetailView(generics.RetrieveAPIView):
    permission_classes = [IsSuperAdmin]
    serializer_class = AdminListingSerializer
    queryset = listings_for_admin()


class AdminListingApproveView(APIView):
    permission_classes = [IsSuperAdmin]

    @extend_schema(request=None, responses={200: AdminListingSerializer})
    def post(self, request, pk):
        listing = get_object_or_404(SellerListing, pk=pk)
        try:
            listing = approve_listing(listing, actor=request.user)
        except DjangoValidationError as exc:
            raise DRFValidationError({"detail": exc.messages}, code="invalid_state") from exc
        record_audit(
            AuditAction.LISTING_APPROVED,
            actor=request.user,
            target_type="seller_listing",
            target_id=str(listing.id),
            request=request,
        )
        return Response(AdminListingSerializer(listing).data)


class AdminListingRejectView(APIView):
    permission_classes = [IsSuperAdmin]

    @extend_schema(request=ListingReasonActionSerializer, responses={200: AdminListingSerializer})
    def post(self, request, pk):
        listing = get_object_or_404(SellerListing, pk=pk)
        serializer = ListingReasonActionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            listing = reject_listing(
                listing, actor=request.user, reason=serializer.validated_data["reason"]
            )
        except DjangoValidationError as exc:
            raise DRFValidationError({"detail": exc.messages}, code="invalid_state") from exc
        record_audit(
            AuditAction.LISTING_REJECTED,
            actor=request.user,
            target_type="seller_listing",
            target_id=str(listing.id),
            request=request,
        )
        return Response(AdminListingSerializer(listing).data)
