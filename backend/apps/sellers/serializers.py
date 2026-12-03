from rest_framework import serializers

from .models import KycDocument, KycDocumentType, SellerProfile


class KycDocumentSerializer(serializers.ModelSerializer):
    """Seller's own view of their document. No reviewer identity (admin-mediated only)."""

    class Meta:
        model = KycDocument
        fields = ["id", "document_type", "scan_status", "created_at", "updated_at"]
        read_only_fields = fields


class SellerProfileSerializer(serializers.ModelSerializer):
    """Seller's own verification status. Reviewer identity is never shown to the seller."""

    documents = KycDocumentSerializer(many=True, read_only=True)

    class Meta:
        model = SellerProfile
        fields = [
            "status",
            "submitted_at",
            "reviewed_at",
            "rejection_reason",
            "suspended_reason",
            "documents",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields


class KycDocumentUploadSerializer(serializers.Serializer):
    document_type = serializers.ChoiceField(choices=KycDocumentType.choices)
    file = serializers.FileField()


class AdminKycDocumentSerializer(serializers.ModelSerializer):
    download_url = serializers.SerializerMethodField()

    class Meta:
        model = KycDocument
        fields = ["id", "document_type", "scan_status", "download_url", "created_at", "updated_at"]
        read_only_fields = fields

    def get_download_url(self, obj) -> str:
        from django.urls import reverse

        return reverse(
            "seller-admin-document-download",
            kwargs={"pk": obj.seller_profile.organization_id, "document_id": obj.id},
        )


class AdminSellerProfileSerializer(serializers.ModelSerializer):
    """Super Admin view: full verification detail, including reviewer identity."""

    organization_id = serializers.UUIDField(source="organization.id", read_only=True)
    organization_name = serializers.CharField(source="organization.name", read_only=True)
    reviewed_by_public_id = serializers.CharField(
        source="reviewed_by.public_id", read_only=True, default=""
    )
    documents = AdminKycDocumentSerializer(many=True, read_only=True)

    class Meta:
        model = SellerProfile
        fields = [
            "organization_id",
            "organization_name",
            "status",
            "submitted_at",
            "reviewed_at",
            "reviewed_by_public_id",
            "rejection_reason",
            "suspended_at",
            "suspended_reason",
            "documents",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields


class SellerReasonActionSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=500, allow_blank=False, trim_whitespace=True)
