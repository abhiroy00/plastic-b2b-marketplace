from rest_framework import serializers

from apps.requirements.serializers import SellerFacingRequirementSerializer

from .models import RequirementAssignment


class AdminAssignmentSerializer(serializers.ModelSerializer):
    requirement_public_id = serializers.CharField(source="requirement.public_id", read_only=True)
    seller_organization_id = serializers.UUIDField(
        source="seller_profile.organization.id", read_only=True
    )
    seller_organization_name = serializers.CharField(
        source="seller_profile.organization.name", read_only=True
    )
    assigned_by_public_id = serializers.CharField(
        source="assigned_by.public_id", read_only=True, default=""
    )

    class Meta:
        model = RequirementAssignment
        fields = [
            "id",
            "requirement",
            "requirement_public_id",
            "seller_organization_id",
            "seller_organization_name",
            "status",
            "assigned_by_public_id",
            "responded_at",
            "rejection_reason",
            "created_at",
        ]
        read_only_fields = fields


class EligibleSellerSerializer(serializers.Serializer):
    """Phase 13 (suggestion only, never auto-assigned): ``available_kg`` and
    ``meets_quantity`` surface the existing eligible-seller selector's
    stock-sufficiency signal to the admin's assignment picker."""

    seller_profile_id = serializers.UUIDField(source="id")
    organization_id = serializers.UUIDField(source="organization.id")
    organization_name = serializers.CharField(source="organization.name")
    available_kg = serializers.DecimalField(max_digits=14, decimal_places=3)
    meets_quantity = serializers.BooleanField()


class AssignSellersSerializer(serializers.Serializer):
    seller_profile_ids = serializers.ListField(
        child=serializers.UUIDField(), allow_empty=False, min_length=1
    )


class SellerAssignmentSerializer(serializers.ModelSerializer):
    """What the assigned seller sees: the requirement's safe (D-05) fields only."""

    requirement = SellerFacingRequirementSerializer(read_only=True)

    class Meta:
        model = RequirementAssignment
        fields = ["id", "requirement", "status", "responded_at", "rejection_reason", "created_at"]
        read_only_fields = fields


class AssignmentReasonActionSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=500, allow_blank=False, trim_whitespace=True)
