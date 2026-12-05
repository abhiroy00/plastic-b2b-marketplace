import logging

from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail

logger = logging.getLogger(__name__)


@shared_task(
    name="apps.notifications.tasks.send_notification_email",
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_backoff_max=600,
    max_retries=3,
)
def send_notification_email(to_email: str, subject: str, message: str) -> None:
    """Dev-only for now (D-16): ``EMAIL_BACKEND`` is the console/Mailpit backend
    until a real provider is approved. Kept in this app rather than reused from
    ``apps.accounts.tasks`` to stay decoupled per the modular-monolith rule."""
    send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [to_email], fail_silently=False)
    logger.info("Notification email sent", extra={"subject": subject})
