import logging

from django.db import connection
from django.http import HttpResponse
from django.shortcuts import render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

from apps.contact.forms import ContactForm
from apps.contact.models import Message
from apps.partners.models import Certificate, Partner
from apps.projects.models import Project
from apps.team.models import TeamMember
from apps.vacancies.models import Vacancy

logger = logging.getLogger(__name__)


def contact_initial(request):
    """Pre-fill the contact form from ``?vacancy=<slug>`` or ``?type=vacancy``."""
    initial = {}
    slug = request.GET.get("vacancy")
    if slug:
        vacancy = Vacancy.objects.active().filter(slug=slug).first()
        if vacancy:
            initial = {"type": Message.Type.VACANCY, "text": f"{Message.Type.VACANCY.label}: {vacancy.title}"}
    elif request.GET.get("type") in Message.Type.values:
        initial = {"type": request.GET["type"]}
    return initial


def home_context(request, form=None):
    partners = list(Partner.objects.active())
    return {
        "projects": Project.objects.published().filter(on_home=True).select_related("category")[:4],
        "team": TeamMember.objects.all(),
        "partners_with_logo": [p for p in partners if p.logo],
        "partners_text": [p for p in partners if not p.logo],
        "certificates": Certificate.objects.all(),
        "form": form or ContactForm(initial=contact_initial(request)),
    }


def home(request):
    return render(request, "core/home.html", home_context(request))


def privacy(request):
    return render(request, "core/privacy.html")


@never_cache
@require_GET
def healthz(request):
    """Liveness/readiness probe: app is up and the database answers."""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
    except Exception:
        logger.exception("Healthcheck: database unavailable")
        return HttpResponse("db unavailable", status=503, content_type="text/plain")
    return HttpResponse("ok", content_type="text/plain")
