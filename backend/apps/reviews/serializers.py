from rest_framework import serializers

from .models import Review


class ReviewSerializer(serializers.ModelSerializer):
    """The customer's own view of their review."""

    class Meta:
        model = Review
        fields = ["id", "order", "rating", "comment", "created_at"]
        read_only_fields = fields


class CreateReviewSerializer(serializers.Serializer):
    rating = serializers.IntegerField(min_value=1, max_value=5)
    comment = serializers.CharField(max_length=1000, required=False, allow_blank=True, default="")


class SellerReviewSerializer(serializers.ModelSerializer):
    """What the seller sees of a review on their own order - the customer's
    identity is never attached here (D-05); only the order's public ID."""

    order_public_id = serializers.CharField(source="order.public_id", read_only=True)

    class Meta:
        model = Review
        fields = ["id", "order_public_id", "rating", "comment", "created_at"]
        read_only_fields = fields


class AdminReviewSerializer(serializers.ModelSerializer):
    order_public_id = serializers.CharField(source="order.public_id", read_only=True)
    customer_organization_name = serializers.CharField(
        source="order.customer_organization.name", read_only=True
    )
    seller_organization_name = serializers.CharField(
        source="order.seller_profile.organization.name", read_only=True
    )

    class Meta:
        model = Review
        fields = [
            "id",
            "order_public_id",
            "customer_organization_name",
            "seller_organization_name",
            "rating",
            "comment",
            "is_hidden",
            "hidden_reason",
            "created_at",
        ]
        read_only_fields = fields


class HideReviewSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=500, allow_blank=False, trim_whitespace=True)
