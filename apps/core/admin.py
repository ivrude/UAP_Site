from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from modeltranslation.admin import TranslationAdmin, TranslationTabularInline

from .admin_utils import SingletonAdminMixin
from .models import Fact, SiteSettings


class FactInline(TranslationTabularInline):
    model = Fact
    extra = 0
    fields = ("value", "label", "order")


@admin.register(SiteSettings)
class SiteSettingsAdmin(SingletonAdminMixin, TranslationAdmin):
    inlines = [FactInline]
    fieldsets = (
        (_("Контакти"), {"fields": ("phone_primary", "phone_secondary", "email", "address")}),
        (_("Соцмережі"), {"fields": ("facebook_url", "linkedin_url", "youtube_url")}),
        (_("Підвал"), {"fields": ("footer_text",)}),
        (_("Політика конфіденційності"), {"classes": ("collapse",), "fields": ("privacy_body",)}),
    )
