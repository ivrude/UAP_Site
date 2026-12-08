import logging

from django.contrib import messages
from django.db import transaction
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.translation import get_language
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from apps.core.views import home_context

from . import ratelimit
from .forms import ContactForm
from .tasks import send_contact_notification

logger = logging.getLogger(__name__)


def _success():
    return redirect(reverse("core:home") + "#form-msg")


@require_POST
def submit(request):
    """POST → validate → save → email → redirect. Without JS this is a normal form submission."""
    ip = ratelimit.client_ip(request)
    form = ContactForm(request.POST)

    if ratelimit.is_limited(ip):
        # Keep the visitor's input on the page, but don't process it.
        kept = ContactForm(initial={k: request.POST.get(k, "") for k in ("name", "email", "type", "text")})
        ctx = home_context(request, kept)
        ctx["form_alert"] = _("Забагато звернень за короткий час. Спробуйте, будь ласка, трохи пізніше.")
        return render(request, "core/home.html", ctx, status=429)

    if not form.is_valid():
        ratelimit.hit_invalid(ip)
        return render(request, "core/home.html", home_context(request, form), status=400)

    ratelimit.hit(ip)
    thanks = _("Дякуємо! Ваше звернення отримано, ми відповімо найближчим часом.")
    if form.is_spam:
        logger.info("Contact form spam dropped (%s)", form.spam_reason)
        messages.success(request, thanks)
        return _success()

    message = form.save()  # saved BEFORE email: an SMTP failure never loses the message
    admin_url = request.build_absolute_uri(reverse("admin:contact_message_change", args=[message.pk]))
    page_language = get_language()

    def enqueue():
        try:
            send_contact_notification.enqueue(message.pk, page_language, admin_url)
        except Exception:
            logger.exception("Could not enqueue email for contact message %s", message.pk)

    # The worker sends the email after the commit; the visitor doesn't wait for SMTP.
    transaction.on_commit(enqueue)
    messages.success(request, thanks)
    return _success()
