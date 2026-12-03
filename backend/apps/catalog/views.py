from django.core.exceptions import ValidationError as DjangoValidationError
from django.http import FileResponse
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework.parsers import MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.services import AuditAction, record_audit
from apps.core.permissions import IsAuthenticatedReadSuperAdminWrite

from .models import MaterialAttribute, MaterialCategory, MaterialGrade
from .selectors import categories_for_user, grades_for_user
from .serializers import (
    MaterialAttributeSerializer,
    MaterialCategorySerializer,
    MaterialGradeDocumentUploadSerializer,
    MaterialGradeSerializer,
    SetSpecificationSerializer,
)
from .services import set_specification


class MaterialCategoryViewSet(viewsets.ModelViewSet):
    serializer_class = MaterialCategorySerializer
    permission_classes = [IsAuthenticatedReadSuperAdminWrite]
    filterset_fields = ["is_active"]
    ordering_fields = ["name", "created_at"]
    ordering = ["name"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return MaterialCategory.objects.none()
        return categories_for_user(self.request.user)

    def perform_create(self, serializer):
        instance = serializer.save()
        record_audit(
            AuditAction.CATALOG_CATEGORY_CREATED,
            actor=self.request.user,
            target_type="material_category",
            target_id=str(instance.id),
            request=self.request,
        )

    def perform_update(self, serializer):
        instance = serializer.save()
        record_audit(
            AuditAction.CATALOG_CATEGORY_UPDATED,
            actor=self.request.user,
            target_type="material_category",
            target_id=str(instance.id),
            request=self.request,
        )


class MaterialAttributeViewSet(viewsets.ModelViewSet):
    serializer_class = MaterialAttributeSerializer
    permission_classes = [IsAuthenticatedReadSuperAdminWrite]
    filterset_fields = ["category", "is_active"]
    ordering_fields = ["name", "created_at"]
    ordering = ["name"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return MaterialAttribute.objects.none()
        return MaterialAttribute.objects.all()

    def perform_create(self, serializer):
        instance = serializer.save()
        record_audit(
            AuditAction.CATALOG_ATTRIBUTE_CREATED,
            actor=self.request.user,
            target_type="material_attribute",
            target_id=str(instance.id),
            request=self.request,
        )

    def perform_update(self, serializer):
        instance = serializer.save()
        record_audit(
            AuditAction.CATALOG_ATTRIBUTE_UPDATED,
            actor=self.request.user,
            target_type="material_attribute",
            target_id=str(instance.id),
            request=self.request,
        )


class MaterialGradeViewSet(viewsets.ModelViewSet):
    serializer_class = MaterialGradeSerializer
    permission_classes = [IsAuthenticatedReadSuperAdminWrite]
    filterset_fields = ["category", "is_active"]
    search_fields = ["name", "code"]
    ordering_fields = ["name", "created_at"]
    ordering = ["category__name", "name"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return MaterialGrade.objects.none()
        return grades_for_user(self.request.user)

    def perform_create(self, serializer):
        instance = serializer.save()
        record_audit(
            AuditAction.CATALOG_GRADE_CREATED,
            actor=self.request.user,
            target_type="material_grade",
            target_id=str(instance.id),
            request=self.request,
        )

    def perform_update(self, serializer):
        instance = serializer.save()
        record_audit(
            AuditAction.CATALOG_GRADE_UPDATED,
            actor=self.request.user,
            target_type="material_grade",
            target_id=str(instance.id),
            request=self.request,
        )

    @action(detail=True, methods=["post"], url_path="specifications")
    def set_specification_action(self, request, pk=None):
        grade = self.get_object()
        serializer = SetSpecificationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            spec = set_specification(
                grade, serializer.validated_data["attribute"], serializer.validated_data["value"]
            )
        except DjangoValidationError as exc:
            raise DRFValidationError({"detail": exc.messages}) from exc
        record_audit(
            AuditAction.CATALOG_GRADE_UPDATED,
            actor=request.user,
            target_type="material_grade",
            target_id=str(grade.id),
            metadata={"attribute": str(spec.attribute_id)},
            request=request,
        )
        grade = self.get_queryset().get(pk=grade.pk)  # refresh: avoid the stale prefetch cache
        return Response(MaterialGradeSerializer(grade).data, status=status.HTTP_201_CREATED)

    @action(
        detail=True,
        methods=["post"],
        url_path="documents",
        permission_classes=[IsAuthenticatedReadSuperAdminWrite],
        parser_classes=[MultiPartParser],
    )
    @extend_schema(
        request=MaterialGradeDocumentUploadSerializer, responses={200: MaterialGradeSerializer}
    )
    def upload_documents(self, request, pk=None):
        grade = self.get_object()
        serializer = MaterialGradeDocumentUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        if "tds_file" in serializer.validated_data:
            grade.tds_file = serializer.validated_data["tds_file"]
        if "sds_file" in serializer.validated_data:
            grade.sds_file = serializer.validated_data["sds_file"]
        grade.save()
        record_audit(
            AuditAction.CATALOG_GRADE_UPDATED,
            actor=request.user,
            target_type="material_grade",
            target_id=str(grade.id),
            request=request,
        )
        return Response(MaterialGradeSerializer(grade).data)


class _GradeDocumentDownloadView(APIView):
    """Streams a TDS/SDS file. Authenticated accounts only - never a public URL (D-13)."""

    permission_classes = [IsAuthenticated]
    field_name = ""

    @extend_schema(responses={200: OpenApiResponse(description="The raw document bytes.")})
    def get(self, request, pk):
        grade = get_object_or_404(MaterialGrade, pk=pk)
        file_field = getattr(grade, self.field_name)
        if not file_field:
            from django.http import Http404

            raise Http404
        filename = file_field.name.rsplit("/", 1)[-1]
        return FileResponse(file_field.open("rb"), as_attachment=True, filename=filename)


class GradeTdsDownloadView(_GradeDocumentDownloadView):
    field_name = "tds_file"


class GradeSdsDownloadView(_GradeDocumentDownloadView):
    field_name = "sds_file"
