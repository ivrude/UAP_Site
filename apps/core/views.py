import logging

from django.db import connection
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_safe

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


@require_safe
def favicon(request):
    """/favicon.ico, which browsers request on their own: served from static files (otherwise every visit
    produced a 404 rendered by Django)."""
    from django.contrib.staticfiles.storage import staticfiles_storage

    with staticfiles_storage.open("img/favicon.ico") as f:
        response = HttpResponse(f.read(), content_type="image/x-icon")
    response["Cache-Control"] = "public, max-age=86400"
    return response


def robots_txt(request):
    """Indexing is closed until DJANGO_SEO_INDEX=1 (staging and pre-launch stay out of search engines)."""
    from django.conf import settings
    from django.urls import reverse

    from .seo import absolute

    if not settings.SEO_INDEX:
        lines = ["User-agent: *", "Disallow: /"]
    else:
        lines = ["User-agent: *", "Disallow: /admin/", "Disallow: /ckeditor5/"]
        lines += [f"Disallow: /{code}/contact/" for code, _name in settings.LANGUAGES]
        lines += ["", f"Sitemap: {absolute(request, reverse('sitemap'))}"]
    return HttpResponse("\n".join(lines) + "\n", content_type="text/plain; charset=utf-8")


@csrf_exempt  # nothing is ever accepted, so there is nothing to protect
def editor_upload_disabled(request):
    """Stub for django-ckeditor-5's image upload: the toolbar has no images, and the library's own view
    stores files under the uploader's file name without our content checks."""
    return JsonResponse({"error": {"message": "Uploads are disabled."}}, status=403)
