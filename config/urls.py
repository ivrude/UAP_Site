from django.conf import settings
from django.conf.urls.i18n import i18n_patterns
from django.contrib import admin
from django.contrib.sitemaps.views import sitemap
from django.urls import include, path, re_path
from django.views.static import serve

from apps.core.sitemaps import sitemaps
from apps.core.views import editor_upload_disabled, favicon, healthz, robots_txt

urlpatterns = [
    path("admin/", admin.site.urls),
    path("healthz/", healthz, name="healthz"),
    path("robots.txt", robots_txt, name="robots"),
    path("favicon.ico", favicon, name="favicon"),
    path("sitemap.xml", sitemap, {"sitemaps": sitemaps}, name="sitemap"),
    # Images inside rich text are not used: the editor's upload endpoint is replaced by a stub that always
    # refuses (same URL name, so the CKEditor widget still renders).
    path("ckeditor5/image_upload/", editor_upload_disabled, name="ck_editor_5_upload_file"),
]

urlpatterns += i18n_patterns(
    path("", include("apps.core.urls")),
    path("projects/", include("apps.projects.urls")),
    path("news/", include("apps.news.urls")),
    path("vacancies/", include("apps.vacancies.urls")),
    path("contact/", include("apps.contact.urls")),
    prefix_default_language=True,
)

if settings.DEBUG or settings.SERVE_MEDIA:
    urlpatterns += [
        re_path(r"^media/(?P<path>.*)$", serve, {"document_root": settings.MEDIA_ROOT}),
    ]
