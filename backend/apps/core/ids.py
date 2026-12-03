"""Public identifier generation (CUxxxxx, SLxxxx, ORD-YYYY-xxxxx, ...).

Internal primary keys remain UUIDs; public IDs are for humans and are unique by
database constraint on the owning table.
"""

from django.db import IntegrityError, transaction
from django.utils import timezone

from .models import IdSequence


def next_sequence_value(key: str) -> int:
    """Atomically increment and return the counter for ``key``.

    Uses a row lock, so concurrent callers never receive the same value.
    """
    with transaction.atomic():
        try:
            seq = IdSequence.objects.select_for_update().get(key=key)
        except IdSequence.DoesNotExist:
            try:
                with transaction.atomic():
                    IdSequence.objects.create(key=key, last_value=0)
            except IntegrityError:
                pass  # another transaction created it first
            seq = IdSequence.objects.select_for_update().get(key=key)
        seq.last_value += 1
        seq.save(update_fields=["last_value"])
        return seq.last_value


def format_public_id(prefix: str, value: int, width: int) -> str:
    return f"{prefix}{value:0{width}d}"


def next_public_id(prefix: str, width: int) -> str:
    return format_public_id(prefix, next_sequence_value(prefix), width)


def next_year_scoped_public_id(prefix: str, width: int) -> str:
    """e.g. ``RFQ-2026-00001``. The counter resets each calendar year (Asia/Kolkata display,
    UTC storage - the sequence key uses the current server year, consistent with other
    year-scoped public IDs like ``ORD-YYYY-xxxxx``)."""
    year = timezone.now().year
    value = next_sequence_value(f"{prefix}-{year}")
    return f"{prefix}-{year}-{value:0{width}d}"
