from django.contrib import admin
from django.utils.translation import gettext_lazy as _

from .models import Message


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    """Read-only inbox: staff can only mark messages as processed."""

    list_display = ("created_at", "type", "name", "email", "short_text", "processed")
    list_display_links = ("created_at", "name")
    list_editable = ("processed",)
    list_filter = ("processed", "type", "created_at")
    search_fields = ("name", "email", "text")
    date_hierarchy = "created_at"
    fields = ("created_at", "type", "name", "email", "text", "consent", "processed")
    readonly_fields = ("created_at", "type", "name", "email", "text", "consent")
    actions = ["mark_processed", "mark_unprocessed"]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser

    @admin.display(description=_("повідомлення"))
    def short_text(self, obj):
        return obj.text if len(obj.text) <= 80 else obj.text[:80] + "…"

    @admin.action(description=_("Позначити як опрацьовані"))
    def mark_processed(self, request, queryset):
        queryset.update(processed=True)

    @admin.action(description=_("Позначити як неопрацьовані"))
    def mark_unprocessed(self, request, queryset):
        queryset.update(processed=False)
