from django.core.exceptions import ValidationError as DjangoValidationError
from django.http import FileResponse
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import generics, status
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework.parsers import MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.services import AuditAction, record_audit
from apps.core.permissions import IsSeller, IsSuperAdmin

from .models import SellerProfile, SellerVerificationStatus
from .selectors import seller_organization_for_user, seller_profiles_for_admin
from .serializers import (
    AdminSellerProfileSerializer,
    KycDocumentUploadSerializer,
    SellerProfileSerializer,
    SellerReasonActionSerializer,
)
from .services import (
    approve_seller,
    get_or_create_seller_profile,
    reinstate_seller,
    reject_seller,
    request_resubmission,
    suspend_seller,
    upload_kyc_document,
)


def _caller_seller_profile(user) -> SellerProfile:
    organization = seller_organization_for_user(user)
    if organization is None:
        raise DRFValidationError(
            {"detail": "No seller organisation found for this account."}, code="not_found"
        )
    return get_or_create_seller_profile(organization)


class SellerMeProfileView(APIView):
    """The caller's own seller verification status and uploaded documents."""

    permission_classes = [IsSeller]

    @extend_schema(responses={200: SellerProfileSerializer})
    def get(self, request):
        profile = _caller_seller_profile(request.user)
        return Response(SellerProfileSerializer(profile).data)


class SellerDocumentUploadView(APIView):
    """Upload (or replace) one KYC document. Only while submission/resubmission is open."""

    permission_classes = [IsSeller]
    parser_classes = [MultiPartParser]

    @extend_schema(request=KycDocumentUploadSerializer, responses={201: SellerProfileSerializer})
    def post(self, request):
        profile = _caller_seller_profile(request.user)
        serializer = KycDocumentUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            upload_kyc_document(
                profile,
                document_type=serializer.validated_data["document_type"],
                uploaded_file=serializer.validated_data["file"],
                actor=request.user,
            )
        except DjangoValidationError as exc:
            raise DRFValidationError({"detail": exc.messages}, code=exc.code or "invalid") from exc

        profile.refresh_from_db()
        record_audit(
            AuditAction.SELLER_DOCUMENT_UPLOADED,
            actor=request.user,
            target_type="organization",
            target_id=str(profile.organization_id),
            metadata={"document_type": serializer.validated_data["document_type"]},
            request=request,
        )
        if profile.status == SellerVerificationStatus.UNDER_REVIEW:
            record_audit(
                AuditAction.SELLER_SUBMITTED_FOR_REVIEW,
                actor=request.user,
                target_type="organization",
                target_id=str(profile.organization_id),
                request=request,
            )
        return Response(SellerProfileSerializer(profile).data, status=status.HTTP_201_CREATED)


class AdminSellerProfileListView(generics.ListAPIView):
    """Super Admin review queue: every seller's verification status."""

    permission_classes = [IsSuperAdmin]
    serializer_class = AdminSellerProfileSerializer
    filterset_fields = ["status"]
    ordering_fields = ["created_at", "submitted_at"]
    ordering = ["-created_at"]
    queryset = seller_profiles_for_admin()


class AdminSellerProfileDetailView(generics.RetrieveAPIView):
    permission_classes = [IsSuperAdmin]
    serializer_class = AdminSellerProfileSerializer
    queryset = seller_profiles_for_admin()
    lookup_field = "organization_id"
    lookup_url_kwarg = "pk"


class AdminKycDocumentDownloadView(APIView):
    """Streams one KYC document's bytes. Admin-only; every access is audited."""

    permission_classes = [IsSuperAdmin]

    @extend_schema(responses={200: OpenApiResponse(description="The raw document bytes.")})
    def get(self, request, pk, document_id):
        profile = get_object_or_404(SellerProfile, organization_id=pk)
        document = get_object_or_404(profile.documents, id=document_id)
        record_audit(
            AuditAction.SELLER_DOCUMENT_DOWNLOADED,
            actor=request.user,
            target_type="organization",
            target_id=str(profile.organization_id),
            metadata={"document_type": document.document_type},
            request=request,
        )
        filename = document.file.name.rsplit("/", 1)[-1]
        return FileResponse(document.file.open("rb"), as_attachment=True, filename=filename)


class _AdminSellerActionView(APIView):
    permission_classes = [IsSuperAdmin]
    audit_action: str = ""

    def _profile(self, pk) -> SellerProfile:
        return get_object_or_404(SellerProfile, organization_id=pk)

    def _respond(self, request, profile):
        record_audit(
            self.audit_action,
            actor=request.user,
            target_type="organization",
            target_id=str(profile.organization_id),
            request=request,
        )
        return Response(AdminSellerProfileSerializer(profile).data)


class AdminSellerApproveView(_AdminSellerActionView):
    audit_action = AuditAction.SELLER_APPROVED

    @extend_schema(request=None, responses={200: AdminSellerProfileSerializer})
    def post(self, request, pk):
        profile = self._profile(pk)
        try:
            profile = approve_seller(profile, actor=request.user)
        except DjangoValidationError as exc:
            raise DRFValidationError({"detail": exc.messages}, code="invalid_state") from exc
        return self._respond(request, profile)


class AdminSellerRejectView(_AdminSellerActionView):
    audit_action = AuditAction.SELLER_REJECTED

    @extend_schema(
        request=SellerReasonActionSerializer, responses={200: AdminSellerProfileSerializer}
    )
    def post(self, request, pk):
        profile = self._profile(pk)
        serializer = SellerReasonActionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            profile = reject_seller(
                profile, actor=request.user, reason=serializer.validated_data["reason"]
            )
        except DjangoValidationError as exc:
            raise DRFValidationError({"detail": exc.messages}, code="invalid_state") from exc
        return self._respond(request, profile)


class AdminSellerRequestResubmissionView(_AdminSellerActionView):
    audit_action = AuditAction.SELLER_RESUBMISSION_REQUESTED

    @extend_schema(
        request=SellerReasonActionSerializer, responses={200: AdminSellerProfileSerializer}
    )
    def post(self, request, pk):
        profile = self._profile(pk)
        serializer = SellerReasonActionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            profile = request_resubmission(
                profile, actor=request.user, reason=serializer.validated_data["reason"]
            )
        except DjangoValidationError as exc:
            raise DRFValidationError({"detail": exc.messages}, code="invalid_state") from exc
        return self._respond(request, profile)


class AdminSellerSuspendView(_AdminSellerActionView):
    audit_action = AuditAction.SELLER_SUSPENDED

    @extend_schema(
        request=SellerReasonActionSerializer, responses={200: AdminSellerProfileSerializer}
    )
    def post(self, request, pk):
        profile = self._profile(pk)
        serializer = SellerReasonActionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            profile = suspend_seller(
                profile, actor=request.user, reason=serializer.validated_data["reason"]
            )
        except DjangoValidationError as exc:
            raise DRFValidationError({"detail": exc.messages}, code="invalid_state") from exc
        return self._respond(request, profile)


class AdminSellerReinstateView(_AdminSellerActionView):
    audit_action = AuditAction.SELLER_REINSTATED

    @extend_schema(request=None, responses={200: AdminSellerProfileSerializer})
    def post(self, request, pk):
        profile = self._profile(pk)
        try:
            profile = reinstate_seller(profile, actor=request.user)
        except DjangoValidationError as exc:
            raise DRFValidationError({"detail": exc.messages}, code="invalid_state") from exc
        return self._respond(request, profile)
