from rest_framework import serializers

from .models import CommunicationThread, Message, MessageAudience


class MessageSerializer(serializers.ModelSerializer):
    """What the customer or seller sees: their own side's messages only - never
    ``audience`` (which would reveal routing/internal-note details that are
    not this caller's business) and never the other party's identity, since
    the other party never appears in this queryset at all (D-05)."""

    class Meta:
        model = Message
        fields = ["id", "sender_role", "body", "created_at"]
        read_only_fields = fields


class AdminMessageSerializer(MessageSerializer):
    """Super Admin sees every message plus its routing state."""

    class Meta(MessageSerializer.Meta):
        fields = [*MessageSerializer.Meta.fields, "audience"]
        read_only_fields = fields


class PostMessageSerializer(serializers.Serializer):
    body = serializers.CharField(max_length=2000, allow_blank=False, trim_whitespace=True)


class AdminPostMessageSerializer(PostMessageSerializer):
    audience = serializers.ChoiceField(choices=MessageAudience.choices)


class AdminThreadSerializer(serializers.ModelSerializer):
    requirement_public_id = serializers.CharField(
        source="assignment.requirement.public_id", read_only=True
    )
    seller_organization_name = serializers.CharField(
        source="assignment.seller_profile.organization.name", read_only=True
    )
    message_count = serializers.IntegerField(source="messages.count", read_only=True)

    class Meta:
        model = CommunicationThread
        fields = [
            "id",
            "assignment",
            "requirement_public_id",
            "seller_organization_name",
            "message_count",
            "created_at",
        ]
        read_only_fields = fields
