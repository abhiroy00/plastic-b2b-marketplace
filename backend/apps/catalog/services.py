from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError
from django.db import transaction

from .models import AttributeDataType, MaterialAttribute, MaterialGrade, MaterialSpecification


@transaction.atomic
def set_specification(grade: MaterialGrade, attribute: MaterialAttribute, value: str):
    """Create or replace a grade's value for one attribute, typed by the attribute's data type."""
    if attribute.category_id is not None and attribute.category_id != grade.category_id:
        raise ValidationError(
            "This attribute does not apply to the grade's category.", code="attribute_mismatch"
        )
    defaults = {"value_text": "", "value_number": None}
    if attribute.data_type == AttributeDataType.NUMBER:
        try:
            defaults["value_number"] = Decimal(value)
        except (TypeError, ValueError, InvalidOperation) as exc:
            raise ValidationError("Value must be a number.", code="invalid_number") from exc
    else:
        if attribute.data_type == AttributeDataType.CHOICE and value not in attribute.choices:
            raise ValidationError(
                "Value is not one of the attribute's choices.", code="invalid_choice"
            )
        defaults["value_text"] = value
    spec, _ = MaterialSpecification.objects.update_or_create(
        grade=grade, attribute=attribute, defaults=defaults
    )
    return spec
