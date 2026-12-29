
from rest_framework import serializers

from institutions.models import Institution
from templates_manager.models import DocumentTemplate

from .models import GeneratedDocument


def validate_document_consecutive(
    institution,
    template,
    consecutive,
    instance=None,
):
    """
    Comprueba que el consecutivo no esté registrado
    para la misma institución y plantilla.
    """

    consecutive = (consecutive or "").strip()

    if not consecutive:
        return consecutive

    queryset = GeneratedDocument.objects.filter(
        institution=institution,
        template=template,
        consecutive__iexact=consecutive,
    )

    if instance:
        queryset = queryset.exclude(pk=instance.pk)

    if queryset.exists():
        raise serializers.ValidationError({
            "consecutive": (
                "Este consecutivo ya está registrado "
                "para esta institución y plantilla."
            )
        })

    return consecutive


class GeneratedDocumentSerializer(serializers.ModelSerializer):

    class Meta:
        model = GeneratedDocument
        fields = "__all__"
        read_only_fields = ["created_by", "created_at"]

    def validate(self, attrs):
        institution = attrs.get(
            "institution",
            self.instance.institution if self.instance else None,
        )

        template = attrs.get(
            "template",
            self.instance.template if self.instance else None,
        )

        consecutive = attrs.get(
            "consecutive",
            self.instance.consecutive if self.instance else "",
        )

        if institution and template:

            if template.institution_id != institution.id:
                raise serializers.ValidationError({
                    "template": (
                        "La plantilla seleccionada no pertenece "
                        "a la institución indicada."
                    )
                })

            attrs["consecutive"] = validate_document_consecutive(
                institution=institution,
                template=template,
                consecutive=consecutive,
                instance=self.instance,
            )

        return attrs


class GenerateDocumentSerializer(serializers.Serializer):

    institution = serializers.PrimaryKeyRelatedField(
        queryset=Institution.objects.filter(is_active=True)
    )

    template = serializers.PrimaryKeyRelatedField(
        queryset=DocumentTemplate.objects.filter(is_active=True)
    )

    title = serializers.CharField(
        max_length=250,
        required=False,
        allow_blank=False,
    )

    consecutive = serializers.CharField(
        max_length=60,
        required=False,
        allow_blank=True,
    )

    data = serializers.JSONField(
        required=False,
        default=dict,
        allow_null=False,
    )

    def validate_data(self, value):
        if not isinstance(value, dict):
            raise serializers.ValidationError(
                "Los datos del documento deben ser un objeto JSON."
            )

        return value

    def validate(self, attrs):
        institution = attrs["institution"]
        template = attrs["template"]

        if template.institution_id != institution.id:
            raise serializers.ValidationError({
                "template": (
                    "La plantilla seleccionada no pertenece "
                    "a la institución indicada."
                )
            })

        attrs["consecutive"] = validate_document_consecutive(
            institution=institution,
            template=template,
            consecutive=attrs.get("consecutive", ""),
        )

        return attrs
