from rest_framework import serializers

from apps.organizations.selectors import owner_public_id

from .models import Order


class CustomerOrderSerializer(serializers.ModelSerializer):
    """The customer's view of their own order (D-05, resolved): the seller's
    organisation **name** is shown once an order exists - needed for delivery
    and invoicing - but phone, email, address and other contact details are
    never exposed and remain admin-mediated."""

    order_public_id = serializers.CharField(source="public_id", read_only=True)
    seller_organization_name = serializers.CharField(
        source="seller_profile.organization.name", read_only=True
    )
    listing_grade = serializers.CharField(source="listing.grade.name", read_only=True)

    class Meta:
        model = Order
        fields = [
            "id",
            "order_public_id",
            "seller_organization_name",
            "listing_grade",
            "quantity_kg",
            "price_per_kg",
            "total_amount",
            "status",
            "payment_confirmed_at",
            "cancelled_at",
            "cancelled_reason",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields


class SellerOrderSerializer(serializers.ModelSerializer):
    """The seller's view of their own order (D-05, resolved): the customer's
    organisation **name** is shown once an order exists; contact details stay
    hidden. D-06 still applies in reverse before this point - the customer is
    otherwise never identified to the seller beyond this."""

    order_public_id = serializers.CharField(source="public_id", read_only=True)
    customer_organization_name = serializers.CharField(
        source="customer_organization.name", read_only=True
    )
    listing_grade = serializers.CharField(source="listing.grade.name", read_only=True)

    class Meta:
        model = Order
        fields = [
            "id",
            "order_public_id",
            "customer_organization_name",
            "listing_grade",
            "quantity_kg",
            "price_per_kg",
            "total_amount",
            "status",
            "payment_confirmed_at",
            "cancelled_at",
            "cancelled_reason",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields


class AdminOrderSerializer(serializers.ModelSerializer):
    """Super Admin view: full identity of both parties (internal use only)."""

    order_public_id = serializers.CharField(source="public_id", read_only=True)
    customer_organization_name = serializers.CharField(
        source="customer_organization.name", read_only=True
    )
    customer_public_id = serializers.SerializerMethodField()
    seller_organization_name = serializers.CharField(
        source="seller_profile.organization.name", read_only=True
    )
    seller_public_id = serializers.SerializerMethodField()
    listing_grade = serializers.CharField(source="listing.grade.name", read_only=True)

    class Meta:
        model = Order
        fields = [
            "id",
            "order_public_id",
            "customer_organization_name",
            "customer_public_id",
            "seller_organization_name",
            "seller_public_id",
            "listing_grade",
            "quantity_kg",
            "price_per_kg",
            "total_amount",
            "status",
            "payment_confirmed_at",
            "cancelled_at",
            "cancelled_reason",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields

    def get_customer_public_id(self, obj: Order) -> str:
        return owner_public_id(obj.customer_organization)

    def get_seller_public_id(self, obj: Order) -> str:
        return owner_public_id(obj.seller_profile.organization)


class CancelOrderSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=500, allow_blank=False, trim_whitespace=True)


class PaymentFailedSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=500, allow_blank=False, trim_whitespace=True)
