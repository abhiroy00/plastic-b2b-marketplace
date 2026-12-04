from django.core.exceptions import ValidationError
from django.db import transaction

from apps.orders.models import Order, OrderStatus

from .models import Review


@transaction.atomic
def create_review(order: Order, *, actor, rating: int, comment: str = "") -> Review:
    """D-14: only a **completed** order may be reviewed (the fully verified
    end-state), and only once - the ``OneToOneField`` on ``Order`` is the
    idempotency/uniqueness anchor, same pattern as ``Payment``/``Invoice``."""
    if order.status != OrderStatus.COMPLETED:
        raise ValidationError(
            f"Cannot review an order while status is '{order.status}'.", code="invalid_state"
        )
    if Review.objects.filter(order=order).exists():
        raise ValidationError("This order has already been reviewed.", code="already_reviewed")
    return Review.objects.create(order=order, rating=rating, comment=comment)


def hide_review(review: Review, *, actor, reason: str) -> Review:
    review.is_hidden = True
    review.hidden_reason = reason
    review.save(update_fields=["is_hidden", "hidden_reason", "updated_at"])
    return review


def unhide_review(review: Review, *, actor) -> Review:
    review.is_hidden = False
    review.hidden_reason = ""
    review.save(update_fields=["is_hidden", "hidden_reason", "updated_at"])
    return review
