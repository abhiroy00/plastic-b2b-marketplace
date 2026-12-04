from decimal import Decimal

from rest_framework import serializers

from apps.inventory.models import ListingStatus, SellerListing
from apps.organizations.selectors import owner_public_id

from .models import Quotation


class SellerQuotationSerializer(serializers.ModelSerializer):
    """The seller's own view of their quotation - full detail, nothing withheld
    (it is their own quote)."""

    requirement_id = serializers.UUIDField(source="assignment.requirement_id", read_only=True)
    requirement_public_id = serializers.CharField(
        source="assignment.requirement.public_id", read_only=True
    )

    class Meta:
        model = Quotation
        fields = [
            "id",
            "public_id",
            "assignment",
            "listing",
            "requirement_id",
            "requirement_public_id",
            "version",
            "status",
            "price_per_kg",
            "quantity_kg",
            "delivery_terms",
            "payment_terms",
            "notes",
            "revision_note",
            "rejection_reason",
            "shared_at",
            "expires_at",
            "responded_at",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields


class SubmitQuotationSerializer(serializers.Serializer):
    listing = serializers.PrimaryKeyRelatedField(
        queryset=SellerListing.objects.filter(status=ListingStatus.APPROVED, is_active=True),
        help_text="The seller's own listing being quoted from - must match the "
        "requirement's grade (or category, if no grade was specified).",
    )
    price_per_kg = serializers.DecimalField(
        max_digits=12, decimal_places=2, min_value=Decimal("0.01")
    )
    quantity_kg = serializers.DecimalField(
        max_digits=14, decimal_places=3, min_value=Decimal("0.001")
    )
    delivery_terms = serializers.CharField(max_length=500, required=False, allow_blank=True)
    payment_terms = serializers.CharField(max_length=500, required=False, allow_blank=True)
    notes = serializers.CharField(max_length=1000, required=False, allow_blank=True)


class AdminQuotationSerializer(serializers.ModelSerializer):
    """Super Admin review view: full seller and customer organisation identity
    (internal use only - never forwarded as-is to the customer)."""

    requirement_id = serializers.UUIDField(source="assignment.requirement_id", read_only=True)
    requirement_public_id = serializers.CharField(
        source="assignment.requirement.public_id", read_only=True
    )
    customer_organization_name = serializers.CharField(
        source="assignment.requirement.customer_organization.name", read_only=True
    )
    seller_profile_id = serializers.UUIDField(source="assignment.seller_profile_id", read_only=True)
    seller_organization_name = serializers.CharField(
        source="assignment.seller_profile.organization.name", read_only=True
    )

    class Meta:
        model = Quotation
        fields = [
            "id",
            "public_id",
            "assignment",
            "listing",
            "requirement_id",
            "requirement_public_id",
            "customer_organization_name",
            "seller_profile_id",
            "seller_organization_name",
            "version",
            "status",
            "price_per_kg",
            "quantity_kg",
            "delivery_terms",
            "payment_terms",
            "notes",
            "revision_note",
            "rejection_reason",
            "shared_at",
            "expires_at",
            "responded_at",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields


class RevisionRequestSerializer(serializers.Serializer):
    note = serializers.CharField(max_length=500, allow_blank=False, trim_whitespace=True)


class RejectQuotationSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=500, allow_blank=False, trim_whitespace=True)


class CustomerQuotationSerializer(serializers.ModelSerializer):
    """What the customer may see of a quotation (D-06): the seller's **public ID
    only** - never the seller's organisation name or any other identity. Only
    ever served once ``status`` is ``shared`` or later (see
    ``selectors.quotations_for_customer``)."""

    requirement_id = serializers.UUIDField(source="assignment.requirement_id", read_only=True)
    requirement_public_id = serializers.CharField(
        source="assignment.requirement.public_id", read_only=True
    )
    assignment_id = serializers.UUIDField(read_only=True)
    seller_public_id = serializers.SerializerMethodField()

    class Meta:
        model = Quotation
        fields = [
            "id",
            "public_id",
            "requirement_id",
            "requirement_public_id",
            "assignment_id",
            "seller_public_id",
            "price_per_kg",
            "quantity_kg",
            "delivery_terms",
            "payment_terms",
            "notes",
            "status",
            "shared_at",
            "expires_at",
            "responded_at",
            "created_at",
        ]
        read_only_fields = fields

    def get_seller_public_id(self, obj: Quotation) -> str:
        return owner_public_id(obj.assignment.seller_profile.organization)
