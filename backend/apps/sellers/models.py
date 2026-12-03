from django.conf import settings
from django.db import models

from apps.core.malware_scan import ScanStatus
from apps.core.models import TimeStampedModel
from apps.core.storage import private_storage
from apps.organizations.models import Organization


class SellerVerificationStatus(models.TextChoices):
    PENDING_SUBMISSION = "pending_submission", "Pending submission"
    UNDER_REVIEW = "under_review", "Under review"
    APPROVED = "approved", "Approved"
    REJECTED = "rejected", "Rejected"
    RESUBMISSION_REQUIRED = "resubmission_required", "Resubmission required"
    SUSPENDED = "suspended", "Suspended"


class KycDocumentType(models.TextChoices):
    PAN = "pan", "PAN card"
    GST_CERTIFICATE = "gst_certificate", "GST registration certificate"
    BUSINESS_REGISTRATION = "business_registration", "Business registration proof"


REQUIRED_KYC_DOCUMENT_TYPES = frozenset(KycDocumentType.values)


def _kyc_upload_path(instance: "KycDocument", filename: str) -> str:
    return f"kyc/{instance.seller_profile.organization_id}/{instance.document_type}/{filename}"


class SellerProfile(TimeStampedModel):
    """Verification state for a seller organisation. One per seller org."""

    organization = models.OneToOneField(
        Organization, on_delete=models.CASCADE, related_name="seller_profile"
    )
    status = models.CharField(
        max_length=25,
        choices=SellerVerificationStatus.choices,
        default=SellerVerificationStatus.PENDING_SUBMISSION,
    )
    submitted_at = models.DateTimeField(null=True, blank=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
    )
    rejection_reason = models.CharField(max_length=500, blank=True)
    suspended_at = models.DateTimeField(null=True, blank=True)
    suspended_reason = models.CharField(max_length=500, blank=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(status__in=SellerVerificationStatus.values),
                name="seller_profile_status_valid",
            )
        ]
        indexes = [models.Index(fields=["status"], name="seller_profile_status_idx")]

    def __str__(self) -> str:
        return f"Seller profile for {self.organization_id} ({self.status})"


class KycDocument(TimeStampedModel):
    """One uploaded KYC document per (seller, document type). Re-upload replaces it."""

    seller_profile = models.ForeignKey(
        SellerProfile, on_delete=models.CASCADE, related_name="documents"
    )
    document_type = models.CharField(max_length=30, choices=KycDocumentType.choices)
    file = models.FileField(upload_to=_kyc_upload_path, storage=private_storage)
    content_type = models.CharField(max_length=100)
    scan_status = models.CharField(
        max_length=20, choices=ScanStatus.choices, default=ScanStatus.PENDING
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["seller_profile", "document_type"], name="kyc_document_one_per_type"
            )
        ]

    def __str__(self) -> str:
        return f"{self.document_type} for {self.seller_profile.organization_id}"


class SellerStatusHistory(TimeStampedModel):
    """Append-only trail of seller verification state transitions."""

    seller_profile = models.ForeignKey(
        SellerProfile, on_delete=models.CASCADE, related_name="status_history"
    )
    from_status = models.CharField(max_length=25, choices=SellerVerificationStatus.choices)
    to_status = models.CharField(max_length=25, choices=SellerVerificationStatus.choices)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    reason = models.CharField(max_length=500, blank=True)

    class Meta:
        indexes = [models.Index(fields=["seller_profile", "-created_at"], name="seller_hist_idx")]

    def __str__(self) -> str:
        return f"{self.from_status} -> {self.to_status}"
