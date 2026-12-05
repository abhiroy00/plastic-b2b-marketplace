from rest_framework import serializers

from .models import PlatformSetting


class PlatformSettingSerializer(serializers.ModelSerializer):
    """FR-ADM-03: generic platform settings. GST/commission (D-02/D-04) keep
    their own typed endpoint in ``apps.payments`` - this one is for any other
    configurable value, so a new setting never needs a code change."""

    class Meta:
        model = PlatformSetting
        fields = ["key", "value", "description", "is_public", "created_at", "updated_at"]
        read_only_fields = ["created_at", "updated_at"]


class UpsertPlatformSettingSerializer(serializers.Serializer):
    value = serializers.JSONField()
    description = serializers.CharField(max_length=255, required=False, allow_blank=True)
    is_public = serializers.BooleanField(required=False, default=False)
