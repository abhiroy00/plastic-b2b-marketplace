import logging

from celery import shared_task
from django.core.management import call_command

logger = logging.getLogger(__name__)


@shared_task(name="apps.core.tasks.ping")
def ping() -> str:
    """Smoke-test task proving broker, worker and result backend are wired."""
    return "pong"


@shared_task(
    name="apps.core.tasks.flush_expired_tokens",
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_backoff_max=600,
    max_retries=3,
)
def flush_expired_tokens() -> None:
    """Idempotent housekeeping: delete expired blacklisted/outstanding refresh tokens."""
    call_command("flushexpiredtokens")
    logger.info("Expired refresh tokens flushed")
