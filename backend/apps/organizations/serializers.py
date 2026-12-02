from rest_framework import serializers

from .models import Organization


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
