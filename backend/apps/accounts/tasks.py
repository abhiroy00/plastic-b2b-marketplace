import logging

from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail

logger = logging.getLogger(__name__)


@shared_task(
    name="apps.accounts.tasks.send_account_email",
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_backoff_max=600,
    max_retries=3,
)
def send_account_email(to_email: str, subject: str, message: str) -> None:
    """Fire-and-forget transactional email (OTP codes, registration confirmation)."""
    send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [to_email], fail_silently=False)
    logger.info("Account email sent", extra={"subject": subject})
