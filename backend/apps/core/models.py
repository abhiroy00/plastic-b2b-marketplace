import uuid

from django.db import models


class TimeStampedModel(models.Model):
    """Abstract base: UUID primary key + UTC timestamps. Public IDs are separate fields."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class IdSequence(models.Model):
    """Gap-tolerant, concurrency-safe counters backing human-readable public IDs."""

    key = models.CharField(max_length=40, primary_key=True)  # e.g. "CU", "SL", "ORD-2026"
    last_value = models.PositiveBigIntegerField(default=0)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(last_value__gte=0), name="idseq_last_value_gte_0"
            ),
        ]

    def __str__(self) -> str:
        return f"{self.key}={self.last_value}"


class PlatformSetting(TimeStampedModel):
    """Admin-configurable platform settings. Never store secrets here."""

    key = models.CharField(max_length=100, unique=True)
    value = models.JSONField(default=dict)
    description = models.CharField(max_length=255, blank=True)
    is_public = models.BooleanField(default=False)

    def __str__(self) -> str:
        return self.key
