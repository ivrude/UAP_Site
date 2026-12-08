from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from modeltranslation.admin import TranslationAdmin

from apps.core.admin_utils import preview

from .models import NewsPost


@admin.register(NewsPost)
class NewsPostAdmin(TranslationAdmin):
    list_display = ("thumb", "title", "date", "published")
    list_display_links = ("thumb", "title")
    list_editable = ("published",)
    list_filter = ("published",)
    date_hierarchy = "date"
    search_fields = ("title_uk", "title_en", "summary_uk", "summary_en")
    readonly_fields = ("cover_preview", "created_at", "updated_at")
    fieldsets = (
        (None, {"fields": ("title", "date", "summary", "body")}),
        (_("Обкладинка"), {"fields": ("cover", "cover_preview", "cover_alt")}),
        (_("Публікація"), {"fields": ("published", "slug", "created_at", "updated_at")}),
    )

    @admin.display(description=_("фото"))
    def thumb(self, obj):
        return preview(obj.cover, 40)

    @admin.display(description=_("прев'ю"))
    def cover_preview(self, obj):
        return preview(obj.cover, 160)
