from rest_framework import serializers

from .models import MaterialAttribute, MaterialCategory, MaterialGrade, MaterialSpecification


class MaterialCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = MaterialCategory
        fields = ["id", "name", "slug", "description", "is_active", "created_at"]
        read_only_fields = ["id", "slug", "created_at"]


class MaterialAttributeSerializer(serializers.ModelSerializer):
    class Meta:
        model = MaterialAttribute
        fields = ["id", "category", "name", "unit", "data_type", "choices", "is_active"]
        read_only_fields = ["id"]


class MaterialSpecificationSerializer(serializers.ModelSerializer):
    attribute_name = serializers.CharField(source="attribute.name", read_only=True)
    unit = serializers.CharField(source="attribute.unit", read_only=True)

    class Meta:
        model = MaterialSpecification
        fields = ["id", "attribute", "attribute_name", "unit", "value_text", "value_number"]
        read_only_fields = ["id", "attribute_name", "unit"]


class SetSpecificationSerializer(serializers.Serializer):
    attribute = serializers.PrimaryKeyRelatedField(queryset=MaterialAttribute.objects.all())
    value = serializers.CharField(allow_blank=True)


class MaterialGradeSerializer(serializers.ModelSerializer):
    specifications = MaterialSpecificationSerializer(many=True, read_only=True)
    category_name = serializers.CharField(source="category.name", read_only=True)
    tds_url = serializers.SerializerMethodField()
    sds_url = serializers.SerializerMethodField()

    class Meta:
        model = MaterialGrade
        fields = [
            "id",
            "category",
            "category_name",
            "name",
            "code",
            "description",
            "is_active",
            "tds_url",
            "sds_url",
            "specifications",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "category_name",
            "tds_url",
            "sds_url",
            "specifications",
            "created_at",
        ]

    def get_tds_url(self, obj) -> str | None:
        from django.urls import reverse

        return reverse("catalog-grade-tds", kwargs={"pk": obj.id}) if obj.tds_file else None

    def get_sds_url(self, obj) -> str | None:
        from django.urls import reverse

        return reverse("catalog-grade-sds", kwargs={"pk": obj.id}) if obj.sds_file else None


class MaterialGradeDocumentUploadSerializer(serializers.Serializer):
    tds_file = serializers.FileField(required=False)
    sds_file = serializers.FileField(required=False)

    def validate(self, attrs):
        if not attrs:
            raise serializers.ValidationError("Provide tds_file and/or sds_file.")
        return attrs
