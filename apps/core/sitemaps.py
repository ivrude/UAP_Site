from urllib.parse import urlsplit

from django.conf import settings
from django.contrib.sitemaps import Sitemap
from django.urls import reverse

from apps.news.models import NewsPost
from apps.projects.models import Project
from apps.vacancies.models import Vacancy


class BaseSitemap(Sitemap):
    """Both languages with hreflang alternates; domain from DJANGO_SITE_URL when it is set."""

    i18n = True
    alternates = True
    x_default = True

    def get_protocol(self, protocol=None):
        return urlsplit(settings.SITE_URL).scheme if settings.SITE_URL else super().get_protocol(protocol)

    def get_domain(self, site=None):
        return urlsplit(settings.SITE_URL).netloc if settings.SITE_URL else super().get_domain(site)


class StaticSitemap(BaseSitemap):
    def items(self):
        return ["core:home", "projects:list", "news:list", "vacancies:list", "core:privacy"]

    def location(self, item):
        return reverse(item)


class ProjectSitemap(BaseSitemap):
    def items(self):
        return Project.objects.published().order_by("pk")

    def location(self, obj):
        return reverse("projects:detail", args=[obj.slug])

    def lastmod(self, obj):
        return obj.updated_at


class NewsSitemap(BaseSitemap):
    def items(self):
        return NewsPost.objects.published().order_by("pk")

    def location(self, obj):
        return reverse("news:detail", args=[obj.slug])

    def lastmod(self, obj):
        return obj.updated_at


class VacancySitemap(BaseSitemap):
    def items(self):
        return Vacancy.objects.active().order_by("pk")

    def location(self, obj):
        return reverse("vacancies:detail", args=[obj.slug])

    def lastmod(self, obj):
        return obj.updated_at


sitemaps = {"pages": StaticSitemap, "projects": ProjectSitemap, "news": NewsSitemap, "vacancies": VacancySitemap}
