import logging

from celery import shared_task

from .services import expire_due_quotations

logger = logging.getLogger(__name__)


@shared_task(
    name="apps.quotations.tasks.expire_due_quotations",
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_backoff_max=600,
    max_retries=3,
)
def expire_due_quotations_task() -> int:
    """D-08: fixed 7-day quotation validity. Idempotent housekeeping - a
    quotation already responded to in the same window is left untouched."""
    count = expire_due_quotations()
    logger.info("Expired due quotations", extra={"count": count})
    return count
