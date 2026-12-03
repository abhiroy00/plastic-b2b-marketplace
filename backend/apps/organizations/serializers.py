from rest_framework import serializers

from .models import Organization, OrganizationProfile


class OrganizationSerializer(serializers.ModelSerializer):
    """Deliberately minimal: no contact, tax, bank or KYC fields are ever exposed here."""

    my_role = serializers.SerializerMethodField()

    class Meta:
        model = Organization
        fields = ["id", "name", "org_type", "is_active", "my_role", "created_at"]
        read_only_fields = fields

    def get_my_role(self, obj) -> str | None:
        mine = getattr(obj, "mine", [])
        return mine[0].role if mine else None


class OrganizationProfileSerializer(serializers.ModelSerializer):
    """Business profile: visible only to org members and Super Admin (see view)."""

    class Meta:
        model = OrganizationProfile
        fields = [
            "gst_number",
            "pan_number",
            "contact_phone",
            "contact_email",
            "registered_address_line1",
            "registered_address_line2",
            "registered_city",
            "registered_state",
            "registered_postal_code",
            "registered_country",
            "billing_same_as_registered",
            "billing_address_line1",
            "billing_address_line2",
            "billing_city",
            "billing_state",
            "billing_postal_code",
            "billing_country",
            "updated_at",
        ]
        read_only_fields = ["updated_at"]
