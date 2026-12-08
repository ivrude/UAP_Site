from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from modeltranslation.admin import TranslationAdmin

from apps.core.admin_utils import preview

from .models import TeamMember


@admin.register(TeamMember)
class TeamMemberAdmin(TranslationAdmin):
    list_display = ("thumb", "name", "position", "order")
    list_display_links = ("thumb", "name")
    list_editable = ("order",)
    search_fields = ("name_uk", "name_en", "position_uk", "position_en")
    fields = ("name", "position", "photo", "photo_preview", "order")
    readonly_fields = ("photo_preview",)

    @admin.display(description=_("фото"))
    def thumb(self, obj):
        return preview(obj.photo, 40)

    @admin.display(description=_("прев'ю"))
    def photo_preview(self, obj):
        return preview(obj.photo, 160)
