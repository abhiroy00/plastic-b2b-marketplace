from decimal import Decimal

from rest_framework import serializers

from .models import Payment, SellerPayout


class PaymentSerializer(serializers.ModelSerializer):
    """The customer's own view of a payment attempt - enough to drive the
    Razorpay checkout widget, nothing admin-internal."""

    class Meta:
        model = Payment
        fields = [
            "id",
            "status",
            "razorpay_order_id",
            "amount",
            "paid_at",
            "failure_reason",
            "created_at",
        ]
        read_only_fields = fields


class ConfirmPaymentSerializer(serializers.Serializer):
    razorpay_payment_id = serializers.CharField(max_length=100)
    razorpay_signature = serializers.CharField(max_length=255, required=False, allow_blank=True)


class FailPaymentSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=500, allow_blank=False, trim_whitespace=True)


class AdminPaymentSerializer(serializers.ModelSerializer):
    """Super Admin view: full GST/commission breakdown - internal use only."""

    order_id = serializers.UUIDField(source="order.id", read_only=True)
    order_public_id = serializers.CharField(source="order.public_id", read_only=True)

    class Meta:
        model = Payment
        fields = [
            "id",
            "order_id",
            "order_public_id",
            "status",
            "razorpay_order_id",
            "razorpay_payment_id",
            "amount",
            "gst_percent",
            "gst_amount",
            "commission_percent",
            "commission_amount",
            "seller_net_amount",
            "paid_at",
            "failure_reason",
            "created_at",
        ]
        read_only_fields = fields


class SellerPayoutSerializer(serializers.ModelSerializer):
    """Super Admin payout queue: full seller identity - internal use only."""

    order_public_id = serializers.CharField(source="order.public_id", read_only=True)
    seller_organization_name = serializers.CharField(
        source="seller_profile.organization.name", read_only=True
    )

    class Meta:
        model = SellerPayout
        fields = [
            "id",
            "order_public_id",
            "seller_organization_name",
            "amount",
            "status",
            "paid_at",
            "note",
            "created_at",
        ]
        read_only_fields = fields


class MarkPayoutPaidSerializer(serializers.Serializer):
    note = serializers.CharField(max_length=500, required=False, allow_blank=True, default="")


class PlatformSettingsSerializer(serializers.Serializer):
    gst_percent = serializers.DecimalField(max_digits=5, decimal_places=2, min_value=Decimal("0"))
    commission_percent = serializers.DecimalField(
        max_digits=5, decimal_places=2, min_value=Decimal("0")
    )
