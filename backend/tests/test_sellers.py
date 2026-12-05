"""Synthetic test data only. Phase 3: seller onboarding and KYC verification."""

import pytest
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile

from apps.core.malware_scan import ScanStatus
from apps.organizations.models import MembershipRole, OrganizationType
from apps.organizations.services import add_member
from apps.sellers.models import (
    KycDocument,
    KycDocumentType,
    SellerProfile,
    SellerVerificationStatus,
)
from apps.sellers.services import (
    approve_seller,
    get_or_create_seller_profile,
    reinstate_seller,
    reject_seller,
    request_resubmission,
    suspend_seller,
    upload_kyc_document,
)

from .factories import AdminFactory, OrganizationFactory, SellerFactory

pytestmark = pytest.mark.django_db

ME_URL = "/api/v1/sellers/me/"
DOCS_URL = "/api/v1/sellers/me/documents/"
ADMIN_LIST_URL = "/api/v1/sellers/admin/"

_PDF_BYTES = b"%PDF-1.4 synthetic test document"


def _pdf():
    return SimpleUploadedFile("document.pdf", _PDF_BYTES, content_type="application/pdf")


@pytest.fixture
def seller_org():
    user = SellerFactory()
    org = OrganizationFactory(org_type=OrganizationType.SELLER)
    add_member(org, user, MembershipRole.OWNER)
    return user, org


def upload_all_required(client, csrf):
    for doc_type in KycDocumentType.values:
        r = client.post(
            DOCS_URL,
            {"document_type": doc_type, "file": _pdf()},
            format="multipart",
            **csrf(client),
        )
        assert r.status_code == 201, r.json()
    return r


# --- Service layer ---------------------------------------------------------------


def test_upload_moves_profile_to_under_review_once_all_required_docs_present(seller_org):
    user, org = seller_org
    profile = get_or_create_seller_profile(org)
    for doc_type in KycDocumentType.values:
        assert profile.status != SellerVerificationStatus.UNDER_REVIEW
        upload_kyc_document(profile, document_type=doc_type, uploaded_file=_pdf(), actor=user)
    profile.refresh_from_db()
    assert profile.status == SellerVerificationStatus.UNDER_REVIEW
    assert profile.submitted_at is not None


def test_reupload_replaces_existing_document_of_same_type(seller_org):
    _, org = seller_org
    profile = get_or_create_seller_profile(org)
    doc1 = upload_kyc_document(
        profile, document_type=KycDocumentType.PAN, uploaded_file=_pdf(), actor=None
    )
    doc2 = upload_kyc_document(
        profile, document_type=KycDocumentType.PAN, uploaded_file=_pdf(), actor=None
    )
    assert doc1.pk == doc2.pk
    assert KycDocument.objects.filter(seller_profile=profile).count() == 1


def test_cannot_upload_while_under_review(seller_org):
    _, org = seller_org
    profile = get_or_create_seller_profile(org)
    for doc_type in KycDocumentType.values:
        upload_kyc_document(profile, document_type=doc_type, uploaded_file=_pdf(), actor=None)
    profile.refresh_from_db()
    assert profile.status == SellerVerificationStatus.UNDER_REVIEW
    with pytest.raises(ValidationError):
        upload_kyc_document(
            profile, document_type=KycDocumentType.PAN, uploaded_file=_pdf(), actor=None
        )


def test_malware_scan_disabled_marks_documents_skipped_dev(settings, seller_org):
    settings.MALWARE_SCAN_ENABLED = False
    _, org = seller_org
    profile = get_or_create_seller_profile(org)
    doc = upload_kyc_document(
        profile, document_type=KycDocumentType.PAN, uploaded_file=_pdf(), actor=None
    )
    assert doc.scan_status == ScanStatus.SKIPPED_DEV


def test_infected_file_is_rejected_and_not_stored(settings, seller_org, monkeypatch):
    settings.MALWARE_SCAN_ENABLED = True
    monkeypatch.setattr("apps.sellers.services.scan_bytes", lambda data: ScanStatus.INFECTED)
    _, org = seller_org
    profile = get_or_create_seller_profile(org)
    with pytest.raises(ValidationError):
        upload_kyc_document(
            profile, document_type=KycDocumentType.PAN, uploaded_file=_pdf(), actor=None
        )
    assert not KycDocument.objects.filter(seller_profile=profile).exists()


def test_scanner_unavailable_fails_closed_never_treated_as_clean(settings, seller_org, monkeypatch):
    from apps.core.malware_scan import ScanUnavailable

    settings.MALWARE_SCAN_ENABLED = True

    def _boom(data):
        raise ScanUnavailable("no connection")

    monkeypatch.setattr("apps.sellers.services.scan_bytes", _boom)
    _, org = seller_org
    profile = get_or_create_seller_profile(org)
    with pytest.raises(ValidationError):
        upload_kyc_document(
            profile, document_type=KycDocumentType.PAN, uploaded_file=_pdf(), actor=None
        )
    assert not KycDocument.objects.filter(seller_profile=profile).exists()


def test_approve_requires_under_review(seller_org):
    admin = AdminFactory()
    _, org = seller_org
    profile = get_or_create_seller_profile(org)
    with pytest.raises(ValidationError):
        approve_seller(profile, actor=admin)


def test_full_lifecycle_approve_suspend_reinstate(seller_org):
    admin = AdminFactory()
    user, org = seller_org
    profile = get_or_create_seller_profile(org)
    for doc_type in KycDocumentType.values:
        upload_kyc_document(profile, document_type=doc_type, uploaded_file=_pdf(), actor=user)
    profile.refresh_from_db()

    profile = approve_seller(profile, actor=admin)
    assert profile.status == SellerVerificationStatus.APPROVED
    assert profile.reviewed_by_id == admin.id

    profile = suspend_seller(profile, actor=admin, reason="Compliance hold")
    assert profile.status == SellerVerificationStatus.SUSPENDED

    profile = reinstate_seller(profile, actor=admin)
    assert profile.status == SellerVerificationStatus.APPROVED

    assert profile.status_history.count() == 4  # submission->under_review (x3 implicit), skip exact


def test_reject_then_resubmission_allows_reupload(seller_org):
    admin = AdminFactory()
    user, org = seller_org
    profile = get_or_create_seller_profile(org)
    for doc_type in KycDocumentType.values:
        upload_kyc_document(profile, document_type=doc_type, uploaded_file=_pdf(), actor=user)
    profile.refresh_from_db()

    profile = reject_seller(profile, actor=admin, reason="PAN illegible")
    assert profile.status == SellerVerificationStatus.REJECTED
    assert profile.rejection_reason == "PAN illegible"

    profile = request_resubmission(profile, actor=admin, reason="Please re-upload PAN")
    assert profile.status == SellerVerificationStatus.RESUBMISSION_REQUIRED

    upload_kyc_document(
        profile, document_type=KycDocumentType.PAN, uploaded_file=_pdf(), actor=user
    )
    profile.refresh_from_db()
    assert profile.status == SellerVerificationStatus.UNDER_REVIEW


# --- API: seller self-service ----------------------------------------------------


def test_seller_me_requires_seller_role(client, do_login, customer):
    do_login(client, customer)
    r = client.get(ME_URL)
    assert r.status_code == 403


def test_seller_me_creates_profile_on_first_access(client, do_login, seller_org):
    user, org = seller_org
    do_login(client, user)
    r = client.get(ME_URL)
    assert r.status_code == 200
    assert r.json()["status"] == SellerVerificationStatus.PENDING_SUBMISSION
    assert SellerProfile.objects.filter(organization=org).exists()


def test_seller_upload_document_and_auto_submit(client, do_login, csrf, seller_org):
    user, _ = seller_org
    do_login(client, user)
    r = upload_all_required(client, csrf)
    assert r.json()["status"] == SellerVerificationStatus.UNDER_REVIEW
    assert len(r.json()["documents"]) == len(KycDocumentType.values)


def test_seller_document_serializer_never_exposes_reviewer_identity(
    client, do_login, csrf, seller_org
):
    user, _ = seller_org
    do_login(client, user)
    r = upload_all_required(client, csrf)
    body = r.json()
    assert "reviewed_by" not in body
    assert "reviewed_by_public_id" not in body
    for doc in body["documents"]:
        assert set(doc) == {"id", "document_type", "scan_status", "created_at", "updated_at"}


def test_upload_rejects_non_pdf_image_content(client, do_login, csrf, seller_org):
    user, _ = seller_org
    do_login(client, user)
    bad_file = SimpleUploadedFile(
        "document.pdf", b"not a real document", content_type="application/pdf"
    )
    r = client.post(
        DOCS_URL,
        {"document_type": KycDocumentType.PAN, "file": bad_file},
        format="multipart",
        **csrf(client),
    )
    assert r.status_code == 400


def test_upload_requires_csrf(client, do_login, seller_org):
    user, _ = seller_org
    do_login(client, user)
    r = client.post(
        DOCS_URL, {"document_type": KycDocumentType.PAN, "file": _pdf()}, format="multipart"
    )
    assert r.status_code == 403


# --- API: admin review ------------------------------------------------------------


def test_admin_list_requires_super_admin(client, do_login, seller_org):
    user, _ = seller_org
    do_login(client, user)
    assert client.get(ADMIN_LIST_URL).status_code == 403


def test_admin_can_list_and_view_seller_with_reviewer_identity(client, do_login, csrf, seller_org):
    user, org = seller_org
    admin = AdminFactory()
    do_login(client, user)
    upload_all_required(client, csrf)

    do_login(client, admin)
    r = client.get(ADMIN_LIST_URL)
    assert r.status_code == 200
    assert r.json()["count"] == 1

    r = client.get(f"{ADMIN_LIST_URL}{org.id}/")
    assert r.status_code == 200
    assert r.json()["organization_id"] == str(org.id)
    for doc in r.json()["documents"]:
        assert "download_url" in doc


def test_admin_approve_reject_resubmission_flow(client, do_login, csrf, seller_org):
    user, org = seller_org
    admin = AdminFactory()
    do_login(client, user)
    upload_all_required(client, csrf)

    do_login(client, admin)
    r = client.post(f"{ADMIN_LIST_URL}{org.id}/approve/", **csrf(client))
    assert r.status_code == 200
    assert r.json()["status"] == SellerVerificationStatus.APPROVED

    r = client.post(
        f"{ADMIN_LIST_URL}{org.id}/suspend/",
        {"reason": "Policy violation"},
        format="json",
        **csrf(client),
    )
    assert r.status_code == 200
    assert r.json()["status"] == SellerVerificationStatus.SUSPENDED

    r = client.post(f"{ADMIN_LIST_URL}{org.id}/reinstate/", **csrf(client))
    assert r.status_code == 200
    assert r.json()["status"] == SellerVerificationStatus.APPROVED


def test_admin_action_without_reason_is_rejected(client, do_login, csrf, seller_org):
    user, org = seller_org
    admin = AdminFactory()
    do_login(client, user)
    upload_all_required(client, csrf)
    do_login(client, admin)
    r = client.post(f"{ADMIN_LIST_URL}{org.id}/reject/", {}, format="json", **csrf(client))
    assert r.status_code == 400


def test_seller_cannot_reach_admin_endpoints(client, do_login, csrf, seller_org):
    user, org = seller_org
    do_login(client, user)
    r = client.post(f"{ADMIN_LIST_URL}{org.id}/approve/", **csrf(client))
    assert r.status_code == 403


def test_admin_document_download_is_audited(client, do_login, csrf, seller_org):
    from apps.audit.models import AuditLog
    from apps.audit.services import AuditAction

    user, org = seller_org
    admin = AdminFactory()
    do_login(client, user)
    upload_all_required(client, csrf)

    do_login(client, admin)
    detail = client.get(f"{ADMIN_LIST_URL}{org.id}/").json()
    doc_id = detail["documents"][0]["id"]
    r = client.get(f"{ADMIN_LIST_URL}{org.id}/documents/{doc_id}/download/")
    assert r.status_code == 200
    assert b"".join(r.streaming_content) == _PDF_BYTES
    assert AuditLog.objects.filter(action=AuditAction.SELLER_DOCUMENT_DOWNLOADED).exists()


def test_cross_tenant_seller_cannot_see_another_sellers_profile_via_admin_list(
    client, do_login, csrf, seller_org
):
    """Not a privacy gap: this endpoint is Super-Admin-only, never seller-facing."""
    user, _org = seller_org
    other_user = SellerFactory()
    other_org = OrganizationFactory(org_type=OrganizationType.SELLER)
    add_member(other_org, other_user, MembershipRole.OWNER)

    do_login(client, user)
    assert client.get(f"{ADMIN_LIST_URL}{other_org.id}/").status_code == 403
