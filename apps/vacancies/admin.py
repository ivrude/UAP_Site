from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from modeltranslation.admin import TranslationAdmin

from .models import Vacancy


@admin.register(Vacancy)
class VacancyAdmin(TranslationAdmin):
    list_display = ("title", "date", "active")
    list_editable = ("active",)
    list_filter = ("active",)
    search_fields = ("title_uk", "title_en", "summary_uk", "summary_en")
    readonly_fields = ("created_at", "updated_at")
    fieldsets = (
        (None, {"fields": ("title", "date", "summary", "body")}),
        (_("Публікація"), {"fields": ("active", "slug", "created_at", "updated_at")}),
    )
