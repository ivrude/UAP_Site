from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from modeltranslation.admin import TranslationAdmin

from apps.core.admin_utils import file_link, preview
from apps.core.images import LOGO_WIDTHS

from .models import Certificate, Partner


@admin.register(Partner)
class PartnerAdmin(TranslationAdmin):
    list_display = ("thumb", "name", "group", "url", "order", "active")
    list_display_links = ("thumb", "name")
    list_editable = ("order", "active")
    list_filter = ("active", "group_uk")
    search_fields = ("name", "group_uk", "group_en")
    fields = ("name", "logo", "logo_preview", "url", "group", "order", "active")
    readonly_fields = ("logo_preview",)

    @admin.display(description=_("логотип"))
    def thumb(self, obj):
        return preview(obj.logo, 32, LOGO_WIDTHS)

    @admin.display(description=_("прев'ю"))
    def logo_preview(self, obj):
        return preview(obj.logo, 96, LOGO_WIDTHS)


@admin.register(Certificate)
class CertificateAdmin(TranslationAdmin):
    list_display = ("name", "sub_name", "pdf", "order")
    list_editable = ("order",)
    search_fields = ("name", "sub_name_uk", "sub_name_en")
    fields = ("name", "sub_name", "file", "order")

    @admin.display(description=_("файл"))
    def pdf(self, obj):
        return file_link(obj.file)
