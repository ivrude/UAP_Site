from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from modeltranslation.admin import TranslationAdmin, TranslationTabularInline

from apps.core.admin_utils import preview

from .models import Category, Project, ProjectImage


@admin.register(Category)
class CategoryAdmin(TranslationAdmin):
    list_display = ("name", "slug", "order", "projects_count")
    list_editable = ("order",)
    search_fields = ("name_uk", "name_en")

    @admin.display(description=_("проєктів"))
    def projects_count(self, obj):
        return obj.projects.count()


class ProjectImageInline(TranslationTabularInline):
    model = ProjectImage
    extra = 1
    fields = ("thumb", "image", "caption", "order")
    readonly_fields = ("thumb",)

    @admin.display(description=_("прев'ю"))
    def thumb(self, obj):
        return preview(obj.image)


@admin.register(Project)
class ProjectAdmin(TranslationAdmin):
    list_display = ("thumb", "title", "category", "on_home", "published", "order", "updated_at")
    list_display_links = ("thumb", "title")
    list_editable = ("on_home", "published", "order")
    list_filter = ("published", "on_home", "category")
    search_fields = ("title_uk", "title_en", "summary_uk", "summary_en")
    list_select_related = ("category",)
    readonly_fields = ("cover_preview", "created_at", "updated_at")
    inlines = [ProjectImageInline]
    fieldsets = (
        (None, {"fields": ("title", "category", "summary", "body")}),
        (_("Обкладинка"), {"fields": ("cover", "cover_preview", "cover_alt")}),
        (_("Публікація"), {"fields": ("published", "on_home", "order", "slug", "created_at", "updated_at")}),
    )

    @admin.display(description=_("фото"))
    def thumb(self, obj):
        return preview(obj.cover, 40)

    @admin.display(description=_("прев'ю"))
    def cover_preview(self, obj):
        return preview(obj.cover, 160)
