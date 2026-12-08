import logging

from django.conf import settings
from django.core.mail import EmailMessage
from django.template.loader import render_to_string
from django.utils import translation

logger = logging.getLogger(__name__)


def send_notification(message, page_language, admin_url):
    """Email staff about a new contact message. Returns True if sent; raises on SMTP errors."""
    recipient = settings.CONTACT_RECIPIENT
    if not recipient:
        logger.warning("CONTACT_RECIPIENT is not set; message %s saved without email", message.pk)
        return False
    with translation.override("uk"):  # staff read emails in Ukrainian
        type_label = str(message.get_type_display())
        # Single line, no control characters (header injection is also rejected by Django itself).
        subject = " ".join(f"[Сайт] {type_label} — {message.name}".split())[:150]
        body = render_to_string("contact/email.txt", {
            "m": message, "type_label": type_label, "page_language": page_language, "admin_url": admin_url,
        })
    EmailMessage(subject, body, settings.DEFAULT_FROM_EMAIL, [recipient], reply_to=[message.email]).send()
    return True
