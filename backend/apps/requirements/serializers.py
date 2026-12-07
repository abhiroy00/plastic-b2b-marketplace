from decimal import Decimal

from rest_framework import serializers

from apps.catalog.models import MaterialCategory, MaterialGrade
from apps.inventory.selectors import listings_for_catalog
from apps.sellers.models import SellerProfile, SellerVerificationStatus

from .models import Requirement


class RequirementSerializer(serializers.ModelSerializer):
    """The customer's own view. Internal admin fields (escalation) are never shown here."""

    category_name = serializers.CharField(source="category.name", read_only=True)
    grade_name = serializers.CharField(source="grade.name", read_only=True, default="")

    class Meta:
        model = Requirement
        fields = [
            "id",
            "public_id",
            "category",
            "category_name",
            "grade",
            "grade_name",
            "quantity_kg",
            "target_price_per_kg",
            "delivery_city",
            "delivery_state",
            "notes",
            "status",
            "booking_mode",
            "cancelled_reason",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [f for f in fields if f not in {"category", "grade"}]


class RequirementCreateSerializer(serializers.Serializer):
    category = serializers.PrimaryKeyRelatedField(
        queryset=MaterialCategory.objects.all(), required=False, allow_null=True
    )
    grade = serializers.PrimaryKeyRelatedField(
        queryset=MaterialGrade.objects.all(), required=False, allow_null=True
    )
    quantity_kg = serializers.DecimalField(
        max_digits=14, decimal_places=3, min_value=Decimal("0.001")
    )
    target_price_per_kg = serializers.DecimalField(
        max_digits=12, decimal_places=2, min_value=Decimal("0"), required=False, allow_null=True
    )
    delivery_city = serializers.CharField(max_length=100, required=False, allow_blank=True)
    delivery_state = serializers.CharField(max_length=100, required=False, allow_blank=True)
    notes = serializers.CharField(
        max_length=1000, required=False, allow_blank=True, trim_whitespace=True
    )
    seller_profile = serializers.PrimaryKeyRelatedField(
        queryset=SellerProfile.objects.filter(status=SellerVerificationStatus.APPROVED),
        required=False,
        allow_null=True,
        write_only=True,
        help_text="Booking Mode B: submit directly to this seller instead of admin assignment.",
    )
    listing = serializers.PrimaryKeyRelatedField(
        queryset=listings_for_catalog(),
        required=False,
        allow_null=True,
        write_only=True,
        help_text=(
            "Booking Mode B from the public storefront: the offer the customer picked. Implies "
            "that offer's seller and grade, so no seller identifier has to be exposed publicly."
        ),
    )

    def validate(self, attrs):
        listing = attrs.pop("listing", None)
        if listing is not None:
            seller_profile = attrs.get("seller_profile")
            if seller_profile is not None and seller_profile.pk != listing.seller_profile_id:
                raise serializers.ValidationError(
                    {"listing": "This offer belongs to a different seller."}
                )
            if attrs.get("grade") is not None and attrs["grade"].pk != listing.grade_id:
                raise serializers.ValidationError(
                    {"listing": "This offer is for a different grade."}
                )
            attrs["seller_profile"] = listing.seller_profile
            attrs["grade"] = listing.grade
        category = attrs.get("category")
        grade = attrs.get("grade")
        if grade is not None:
            if category is not None and grade.category_id != category.id:
                raise serializers.ValidationError(
                    {"grade": "This grade does not belong to the selected category."}
                )
            attrs["category"] = grade.category
        elif category is None:
            raise serializers.ValidationError(
                {"category": "This field is required when no grade is given."}
            )
        return attrs


class AdminRequirementSerializer(RequirementSerializer):
    """Super Admin view: adds the customer's organisation identity and escalation state."""

    organization_id = serializers.UUIDField(source="customer_organization.id", read_only=True)
    organization_name = serializers.CharField(source="customer_organization.name", read_only=True)

    class Meta(RequirementSerializer.Meta):
        fields = [
            *RequirementSerializer.Meta.fields,
            "organization_id",
            "organization_name",
            "is_escalated",
            "escalation_note",
        ]
        read_only_fields = [f for f in fields if f not in {"category", "grade"}]


class RequirementReasonActionSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=500, allow_blank=False, trim_whitespace=True)


class RequirementEscalateSerializer(serializers.Serializer):
    note = serializers.CharField(max_length=500, allow_blank=False, trim_whitespace=True)


class SellerFacingRequirementSerializer(serializers.ModelSerializer):
    """What a seller may see of a requirement (D-05, Phase 5 scope): the customer's
    **public ID only** - never the organisation name, GST, address or contact
    details. The customer stays anonymous to the seller until an order is
    confirmed in a later phase."""

    customer_public_id = serializers.CharField(source="created_by.public_id", read_only=True)
    category_name = serializers.CharField(source="category.name", read_only=True)
    grade_name = serializers.CharField(source="grade.name", read_only=True, default="")

    class Meta:
        model = Requirement
        fields = [
            "id",
            "public_id",
            "customer_public_id",
            "category_name",
            "grade_name",
            "quantity_kg",
            "target_price_per_kg",
            "delivery_city",
            "delivery_state",
            "notes",
            "status",
            "created_at",
        ]
        read_only_fields = fields
