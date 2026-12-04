from rest_framework import serializers

from .models import AuditLog


class AuditLogSerializer(serializers.ModelSerializer):
    """D-05: no raw user object, only the survives-deletion ``actor_public_id`` -
    metadata is whatever the recording call chose to store (never a secret or
    raw PII, per the model's own docstring)."""

    class Meta:
        model = AuditLog
        fields = [
            "id",
            "created_at",
            "actor_public_id",
            "action",
            "target_type",
            "target_id",
            "metadata",
            "ip_address",
        ]
        read_only_fields = fields
