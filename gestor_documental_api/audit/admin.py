from django.contrib import admin

from .models import AuditEvent


@admin.register(AuditEvent)
class AuditEventAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "action",
        "entity_type",
        "entity_id",
        "user",
        "created_at",
    )

    list_filter = (
        "action",
        "entity_type",
        "created_at",
    )

    search_fields = (
        "action",
        "entity_type",
        "entity_id",
        "description",
        "user__username",
    )

    readonly_fields = (
        "user",
        "action",
        "entity_type",
        "entity_id",
        "description",
        "created_at",
    )

    ordering = ("-created_at",)

    date_hierarchy = "created_at"

    list_per_page = 30

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False