from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.core.malware_scan import ScanStatus, ScanUnavailable, scan_bytes
from apps.core.uploads import validate_upload
from apps.organizations.models import Organization

from .models import (
    REQUIRED_KYC_DOCUMENT_TYPES,
    KycDocument,
    SellerProfile,
    SellerStatusHistory,
    SellerVerificationStatus,
)

_UPLOADABLE_STATUSES = {
    SellerVerificationStatus.PENDING_SUBMISSION,
    SellerVerificationStatus.RESUBMISSION_REQUIRED,
}


def get_or_create_seller_profile(organization: Organization) -> SellerProfile:
    profile, _ = SellerProfile.objects.get_or_create(organization=organization)
    return profile


def _transition(profile: SellerProfile, to_status: str, *, actor=None, reason: str = "") -> None:
    SellerStatusHistory.objects.create(
        seller_profile=profile,
        from_status=profile.status,
        to_status=to_status,
        actor=actor,
        reason=reason,
    )
    profile.status = to_status


@transaction.atomic
def upload_kyc_document(
    seller_profile: SellerProfile, *, document_type: str, uploaded_file, actor
) -> KycDocument:
    if seller_profile.status not in _UPLOADABLE_STATUSES:
        raise ValidationError(
            "Documents cannot be uploaded while verification is in this state.",
            code="invalid_state",
        )

    content_type = validate_upload(uploaded_file)
    uploaded_file.seek(0)
    data = uploaded_file.read()
    try:
        scan_status = scan_bytes(data)
    except ScanUnavailable as exc:
        raise ValidationError(
            "The file could not be scanned for malware. Please try again shortly.",
            code="scan_unavailable",
        ) from exc
    if scan_status == ScanStatus.INFECTED:
        raise ValidationError("This file failed a malware scan and was rejected.", code="infected")

    document, _ = KycDocument.objects.update_or_create(
        seller_profile=seller_profile,
        document_type=document_type,
        defaults={"file": uploaded_file, "content_type": content_type, "scan_status": scan_status},
    )

    uploaded_types = set(
        seller_profile.documents.exclude(scan_status=ScanStatus.INFECTED).values_list(
            "document_type", flat=True
        )
    )
    if uploaded_types >= REQUIRED_KYC_DOCUMENT_TYPES:
        _transition(seller_profile, SellerVerificationStatus.UNDER_REVIEW, actor=actor)
        seller_profile.submitted_at = timezone.now()
        seller_profile.save(update_fields=["status", "submitted_at", "updated_at"])
    return document


def _require_status(profile: SellerProfile, allowed: set[str]) -> None:
    if profile.status not in allowed:
        raise ValidationError(
            f"Cannot perform this action while status is '{profile.status}'.",
            code="invalid_state",
        )


@transaction.atomic
def approve_seller(profile: SellerProfile, *, actor) -> SellerProfile:
    _require_status(profile, {SellerVerificationStatus.UNDER_REVIEW})
    _transition(profile, SellerVerificationStatus.APPROVED, actor=actor)
    profile.reviewed_at = timezone.now()
    profile.reviewed_by = actor
    profile.rejection_reason = ""
    profile.save(
        update_fields=["status", "reviewed_at", "reviewed_by", "rejection_reason", "updated_at"]
    )
    return profile


@transaction.atomic
def reject_seller(profile: SellerProfile, *, actor, reason: str) -> SellerProfile:
    _require_status(profile, {SellerVerificationStatus.UNDER_REVIEW})
    _transition(profile, SellerVerificationStatus.REJECTED, actor=actor, reason=reason)
    profile.reviewed_at = timezone.now()
    profile.reviewed_by = actor
    profile.rejection_reason = reason
    profile.save(
        update_fields=["status", "reviewed_at", "reviewed_by", "rejection_reason", "updated_at"]
    )
    return profile


@transaction.atomic
def request_resubmission(profile: SellerProfile, *, actor, reason: str) -> SellerProfile:
    _require_status(
        profile, {SellerVerificationStatus.UNDER_REVIEW, SellerVerificationStatus.REJECTED}
    )
    _transition(profile, SellerVerificationStatus.RESUBMISSION_REQUIRED, actor=actor, reason=reason)
    profile.reviewed_at = timezone.now()
    profile.reviewed_by = actor
    profile.rejection_reason = reason
    profile.save(
        update_fields=["status", "reviewed_at", "reviewed_by", "rejection_reason", "updated_at"]
    )
    return profile


@transaction.atomic
def suspend_seller(profile: SellerProfile, *, actor, reason: str) -> SellerProfile:
    _require_status(profile, {SellerVerificationStatus.APPROVED})
    _transition(profile, SellerVerificationStatus.SUSPENDED, actor=actor, reason=reason)
    profile.suspended_at = timezone.now()
    profile.suspended_reason = reason
    profile.save(update_fields=["status", "suspended_at", "suspended_reason", "updated_at"])
    return profile


@transaction.atomic
def reinstate_seller(profile: SellerProfile, *, actor) -> SellerProfile:
    _require_status(profile, {SellerVerificationStatus.SUSPENDED})
    _transition(profile, SellerVerificationStatus.APPROVED, actor=actor)
    profile.suspended_at = None
    profile.suspended_reason = ""
    profile.save(update_fields=["status", "suspended_at", "suspended_reason", "updated_at"])
    return profile
