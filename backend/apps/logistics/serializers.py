from rest_framework import serializers

from .models import DeliveryRecord, Shipment


class DeliveryRecordSerializer(serializers.ModelSerializer):
    class Meta:
        model = DeliveryRecord
        fields = ["id", "status", "note", "created_at"]
        read_only_fields = fields


class ShipmentSerializer(serializers.ModelSerializer):
    """Same shape for every audience - no contact/address details exist on
    this model at all (D-05), so one serializer is enough here, unlike
    Order/Payment which need per-audience identity scoping."""

    delivery_records = DeliveryRecordSerializer(many=True, read_only=True)

    class Meta:
        model = Shipment
        fields = [
            "id",
            "order",
            "status",
            "carrier_name",
            "tracking_reference",
            "dispatched_at",
            "delivered_at",
            "failure_reason",
            "delivery_records",
            "created_at",
        ]
        read_only_fields = fields


class AdminShipmentSerializer(ShipmentSerializer):
    order_public_id = serializers.CharField(source="order.public_id", read_only=True)
    customer_organization_name = serializers.CharField(
        source="order.customer_organization.name", read_only=True
    )
    seller_organization_name = serializers.CharField(
        source="order.seller_profile.organization.name", read_only=True
    )

    class Meta(ShipmentSerializer.Meta):
        fields = [
            *ShipmentSerializer.Meta.fields,
            "order_public_id",
            "customer_organization_name",
            "seller_organization_name",
        ]
        read_only_fields = fields


class DispatchOrderSerializer(serializers.Serializer):
    carrier_name = serializers.CharField(max_length=200, required=False, allow_blank=True)
    tracking_reference = serializers.CharField(max_length=200, required=False, allow_blank=True)


class DeliveryFailedSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=500, allow_blank=False, trim_whitespace=True)


class DeliveryNoteSerializer(serializers.Serializer):
    note = serializers.CharField(max_length=500, required=False, allow_blank=True, default="")
