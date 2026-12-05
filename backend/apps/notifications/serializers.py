from rest_framework import serializers

from .models import Notification


class NotificationSerializer(serializers.ModelSerializer):
    """Single serializer for every audience: a notification only ever contains
    its own recipient's data (title/body/link), so there is nothing to scope
    away per-audience here, unlike Order/Payment."""

    class Meta:
        model = Notification
        fields = ["id", "notif_type", "title", "body", "link", "is_read", "read_at", "created_at"]
        read_only_fields = fields
