
from pathlib import Path

from rest_framework import serializers

from .models import DocumentCategory, DocumentTemplate


class DocumentCategorySerializer(serializers.ModelSerializer):

    class Meta:
        model = DocumentCategory
        fields = "__all__"


class DocumentTemplateSerializer(serializers.ModelSerializer):

    institution_name = serializers.CharField(
        source="institution.name",
        read_only=True
    )

    category_name = serializers.CharField(
        source="category.name",
        read_only=True
    )

    created_by_name = serializers.CharField(
        source="created_by.get_username",
        read_only=True,
        allow_null=True
    )

    class Meta:
        model = DocumentTemplate
        fields = "__all__"
        read_only_fields = (
            "id",
            "created_by",
            "created_at",
        )

    def validate_institution(self, value):
        if not value.is_active:
            raise serializers.ValidationError(
                "No se pueden registrar plantillas en una institución inactiva."
            )
        return value

    def validate_category(self, value):
        if not value.is_active:
            raise serializers.ValidationError(
                "No se pueden utilizar categorías documentales inactivas."
            )
        return value

    def validate_code(self, value):
        return value.strip().upper()

    def validate_file(self, value):
        extension = Path(value.name).suffix.lower()

        if extension != ".docx":
            raise serializers.ValidationError(
                "El archivo debe tener formato Word (.docx)."
            )

        return value

    def validate(self, attrs):

        institution = attrs.get(
            "institution",
            self.instance.institution if self.instance else None
        )

        code = attrs.get(
            "code",
            self.instance.code if self.instance else None
        )

        if institution and code:

            queryset = DocumentTemplate.objects.filter(
                institution=institution,
                code__iexact=code.strip()
            )

            if self.instance:
                queryset = queryset.exclude(
                    pk=self.instance.pk
                )

            if queryset.exists():
                raise serializers.ValidationError({
                    "code": (
                        "Este código ya está registrado "
                        "para la institución seleccionada."
                    )
                })

        return attrs
