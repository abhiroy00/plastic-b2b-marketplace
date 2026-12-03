from django.db import models
from django.utils.text import slugify

from apps.core.models import TimeStampedModel
from apps.core.storage import private_storage


class MaterialCategory(TimeStampedModel):
    """Canonical catalog category (e.g. Polyethylene, Polypropylene). Admin-managed data,
    never hard-coded - see CLAUDE.md architecture constraints."""

    name = models.CharField(max_length=150, unique=True)
    slug = models.SlugField(max_length=160, unique=True, blank=True)
    description = models.CharField(max_length=500, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        indexes = [models.Index(fields=["is_active"], name="catalog_category_active_idx")]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return self.name


class AttributeDataType(models.TextChoices):
    TEXT = "text", "Text"
    NUMBER = "number", "Number"
    CHOICE = "choice", "Choice"


class MaterialAttribute(TimeStampedModel):
    """A spec field grades can carry (e.g. MFI, density). Category-scoped or global
    (``category`` null) so new attributes never require a code change."""

    category = models.ForeignKey(
        MaterialCategory, on_delete=models.CASCADE, related_name="attributes", null=True, blank=True
    )
    name = models.CharField(max_length=100)
    unit = models.CharField(max_length=30, blank=True)
    data_type = models.CharField(max_length=10, choices=AttributeDataType.choices)
    choices = models.JSONField(default=list, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(data_type__in=AttributeDataType.values),
                name="attribute_data_type_valid",
            )
        ]

    def __str__(self) -> str:
        return self.name


class MaterialGrade(TimeStampedModel):
    """A specific sellable grade within a category (e.g. "PP H030SG")."""

    category = models.ForeignKey(MaterialCategory, on_delete=models.PROTECT, related_name="grades")
    name = models.CharField(max_length=150)
    code = models.CharField(max_length=50, blank=True)
    description = models.CharField(max_length=1000, blank=True)
    tds_file = models.FileField(
        upload_to="catalog/tds/", storage=private_storage, blank=True, null=True
    )
    sds_file = models.FileField(
        upload_to="catalog/sds/", storage=private_storage, blank=True, null=True
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["category__name", "name"]
        constraints = [
            models.UniqueConstraint(fields=["category", "name"], name="grade_category_name_unique")
        ]
        indexes = [models.Index(fields=["category", "is_active"], name="catalog_grade_cat_idx")]

    def __str__(self) -> str:
        return f"{self.category.name} - {self.name}"


class MaterialSpecification(TimeStampedModel):
    """One attribute value for one grade. ``value_number`` is set when the attribute's
    data type is numeric, enabling range filters (e.g. MFI between X and Y)."""

    grade = models.ForeignKey(
        MaterialGrade, on_delete=models.CASCADE, related_name="specifications"
    )
    attribute = models.ForeignKey(
        MaterialAttribute, on_delete=models.CASCADE, related_name="specifications"
    )
    value_text = models.CharField(max_length=200, blank=True)
    value_number = models.DecimalField(max_digits=12, decimal_places=4, null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["grade", "attribute"], name="specification_grade_attribute_unique"
            )
        ]

    def __str__(self) -> str:
        return f"{self.grade} / {self.attribute}"
