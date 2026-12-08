from django.contrib import admin
from django.shortcuts import redirect
from django.urls import reverse
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _


def preview(file, height=56, widths=None):
    from .images import PHOTO_WIDTHS, smallest_url

    if not file:
        return "—"
    url = smallest_url(file, widths or PHOTO_WIDTHS)
    return format_html(
        '<img src="{}" alt="" style="height:{}px;width:auto;max-width:160px;object-fit:contain;'
        'border-radius:4px;background:#e8ecf0">',
        url,
        height,
    )


def file_link(file):
    if not file:
        return "—"
    return format_html('<a href="{}" target="_blank" rel="noopener">{}</a>', file.url, _("Відкрити"))


class SingletonAdminMixin:
    """Admin for a singleton: the list view opens the only object; no add (once it exists) or delete."""

    def has_add_permission(self, request):
        return not self.model.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False

    def changelist_view(self, request, extra_context=None):
        obj = self.model.load()
        opts = self.model._meta
        return redirect(reverse(f"admin:{opts.app_label}_{opts.model_name}_change", args=[obj.pk]))


admin.site.site_header = _("Укратомприлад — адміністрування")
admin.site.site_title = _("Укратомприлад")
admin.site.index_title = _("Керування сайтом")
