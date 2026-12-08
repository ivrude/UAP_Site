import logging

from django_tasks import task

from .models import Message
from .notify import send_notification

logger = logging.getLogger(__name__)


@task()
def send_contact_notification(message_id: int, page_language: str, admin_url: str) -> bool:
    """Runs in the `worker` service. Arguments are JSON-serialisable (stored in the task queue)."""
    message = Message.objects.filter(pk=message_id).first()
    if message is None:  # deleted before the worker got to it
        logger.info("Contact message %s no longer exists; email skipped", message_id)
        return False
    try:
        return send_notification(message, page_language, admin_url)
    except Exception:
        logger.exception("Could not email contact message %s", message_id)
        raise  # marks the task as FAILED (visible in admin → Django Tasks DB)
