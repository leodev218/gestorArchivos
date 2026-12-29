
from django.contrib import admin

from .models import DocumentCategory, DocumentTemplate


@admin.register(DocumentCategory)
class DocumentCategoryAdmin(admin.ModelAdmin):

    list_display = (
        "name",
        "is_active",
    )

    search_fields = (
        "name",
        "description",
    )

    list_filter = (
        "is_active",
    )

    ordering = (
        "name",
    )

    list_per_page = 25


@admin.register(DocumentTemplate)
class DocumentTemplateAdmin(admin.ModelAdmin):

    list_display = (
        "name",
        "code",
        "institution",
        "category",
        "version",
        "is_active",
        "created_at",
    )

    search_fields = (
        "name",
        "code",
        "institution__name",
        "category__name",
    )

    list_filter = (
        "institution",
        "category",
        "is_active",
    )

    autocomplete_fields = (
        "institution",
        "category",
    )

    readonly_fields = (
        "created_by",
        "created_at",
    )

    fieldsets = (
        (
            "Información de la plantilla",
            {
                "fields": (
                    "institution",
                    "category",
                    "name",
                    "code",
                    "version",
                    "description",
                )
            },
        ),
        (
            "Archivo documental",
            {
                "fields": (
                    "file",
                    "is_active",
                )
            },
        ),
        (
            "Información de registro",
            {
                "fields": (
                    "created_by",
                    "created_at",
                )
            },
        ),
    )

    ordering = (
        "institution__name",
        "category__name",
        "name",
    )

    list_per_page = 25

    def get_queryset(self, request):
        queryset = super().get_queryset(request)

        return queryset.select_related(
            "institution",
            "category",
            "created_by",
        )

    def save_model(self, request, obj, form, change):
        if not change and not obj.created_by_id:
            obj.created_by = request.user

        super().save_model(request, obj, form, change)
