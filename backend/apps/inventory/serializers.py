from decimal import Decimal

from rest_framework import serializers

from apps.catalog.models import MaterialGrade

from .models import InventoryTransaction, InventoryTransactionType, ListingUnit, SellerListing


class ListingBrowseSerializer(serializers.ModelSerializer):
    """Catalog browse view (any signed-in account, D-13). Seller business name is
    shown (needed for Booking Mode B seller selection); contact/KYC/bank details
    never are."""

    grade_name = serializers.CharField(source="grade.name", read_only=True)
    category_name = serializers.CharField(source="grade.category.name", read_only=True)
    seller_organization_name = serializers.CharField(
        source="seller_profile.organization.name", read_only=True
    )
    seller_profile_id = serializers.UUIDField(source="seller_profile.id", read_only=True)
    quantity_available_kg = serializers.DecimalField(
        source="inventory.quantity_available_kg", max_digits=14, decimal_places=3, read_only=True
    )

    class Meta:
        model = SellerListing
        fields = [
            "id",
            "grade",
            "grade_name",
            "category_name",
            "seller_organization_name",
            "seller_profile_id",
            "price_per_kg",
            "display_unit",
            "moq_kg",
            "packaging",
            "lead_time_days",
            "hsn_code",
            "quantity_available_kg",
            "created_at",
        ]
        read_only_fields = fields


class SellerListingSerializer(serializers.ModelSerializer):
    """Seller's own view. Reviewer identity is never shown (admin-mediated only)."""

    grade_name = serializers.CharField(source="grade.name", read_only=True)
    quantity_available_kg = serializers.DecimalField(
        source="inventory.quantity_available_kg", max_digits=14, decimal_places=3, read_only=True
    )
    reserved_kg = serializers.DecimalField(
        source="inventory.reserved_kg", max_digits=14, decimal_places=3, read_only=True
    )

    class Meta:
        model = SellerListing
        fields = [
            "id",
            "grade",
            "grade_name",
            "price_per_kg",
            "display_unit",
            "moq_kg",
            "packaging",
            "lead_time_days",
            "hsn_code",
            "status",
            "rejection_reason",
            "reviewed_at",
            "is_active",
            "quantity_available_kg",
            "reserved_kg",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            f for f in fields if f not in {"packaging", "lead_time_days", "hsn_code"}
        ]


class CreateListingSerializer(serializers.Serializer):
    grade = serializers.PrimaryKeyRelatedField(
        queryset=MaterialGrade.objects.filter(is_active=True)
    )
    price_per_kg = serializers.DecimalField(
        max_digits=12, decimal_places=2, min_value=Decimal("0.01")
    )
    display_unit = serializers.ChoiceField(choices=ListingUnit.choices, default=ListingUnit.KG)
    moq_kg = serializers.DecimalField(max_digits=12, decimal_places=3, min_value=Decimal("0.001"))
    packaging = serializers.CharField(max_length=100, allow_blank=True, required=False, default="")
    lead_time_days = serializers.IntegerField(min_value=0, required=False, default=0)
    hsn_code = serializers.CharField(max_length=20, allow_blank=True, required=False, default="")


class UpdateListingSerializer(serializers.Serializer):
    price_per_kg = serializers.DecimalField(
        max_digits=12, decimal_places=2, min_value=Decimal("0.01"), required=False
    )
    display_unit = serializers.ChoiceField(choices=ListingUnit.choices, required=False)
    moq_kg = serializers.DecimalField(
        max_digits=12, decimal_places=3, min_value=Decimal("0.001"), required=False
    )
    packaging = serializers.CharField(max_length=100, allow_blank=True, required=False)
    lead_time_days = serializers.IntegerField(min_value=0, required=False)
    hsn_code = serializers.CharField(max_length=20, allow_blank=True, required=False)


class AdminListingSerializer(SellerListingSerializer):
    organization_id = serializers.UUIDField(source="seller_profile.organization_id", read_only=True)
    organization_name = serializers.CharField(
        source="seller_profile.organization.name", read_only=True
    )
    reviewed_by_public_id = serializers.CharField(
        source="reviewed_by.public_id", read_only=True, default=""
    )

    class Meta(SellerListingSerializer.Meta):
        fields = [
            *SellerListingSerializer.Meta.fields,
            "organization_id",
            "organization_name",
            "reviewed_by_public_id",
        ]
        read_only_fields = fields


class ListingReasonActionSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=500, allow_blank=False, trim_whitespace=True)


class InventoryTransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = InventoryTransaction
        fields = ["id", "transaction_type", "change_kg", "balance_after_kg", "note", "created_at"]
        read_only_fields = fields


class AdjustInventorySerializer(serializers.Serializer):
    change_kg = serializers.DecimalField(max_digits=14, decimal_places=3)
    transaction_type = serializers.ChoiceField(choices=InventoryTransactionType.choices)
    note = serializers.CharField(max_length=300, allow_blank=True, required=False, default="")

    def validate_change_kg(self, value):
        if value == 0:
            raise serializers.ValidationError("change_kg must not be zero.")
        return value
