from rest_framework import serializers

from .models import Complaint


class ComplaintSerializer(serializers.ModelSerializer):
    """What the customer or seller sees of a complaint on their own order -
    identical shape for both, since there is no cross-party identity to
    withhold here beyond what the order itself already exposes (D-05)."""

    order_public_id = serializers.CharField(source="order.public_id", read_only=True)

    class Meta:
        model = Complaint
        fields = [
            "id",
            "public_id",
            "order",
            "order_public_id",
            "raised_by_role",
            "description",
            "status",
            "resolution_note",
            "resolved_at",
            "created_at",
        ]
        read_only_fields = fields


class AdminComplaintSerializer(ComplaintSerializer):
    customer_organization_name = serializers.CharField(
        source="order.customer_organization.name", read_only=True
    )
    seller_organization_name = serializers.CharField(
        source="order.seller_profile.organization.name", read_only=True
    )

    class Meta(ComplaintSerializer.Meta):
        fields = [
            *ComplaintSerializer.Meta.fields,
            "customer_organization_name",
            "seller_organization_name",
        ]
        read_only_fields = fields


class RaiseComplaintSerializer(serializers.Serializer):
    description = serializers.CharField(max_length=2000, allow_blank=False, trim_whitespace=True)


class ResolveComplaintSerializer(serializers.Serializer):
    resolution_note = serializers.CharField(
        max_length=1000, allow_blank=False, trim_whitespace=True
    )
