from django.utils.text import slugify
from django.http import FileResponse

from rest_framework.viewsets import ModelViewSet
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework import serializers, status
from rest_framework.exceptions import NotFound

from audit.services import record_event

from .models import GeneratedDocument
from .serializers import (
    GeneratedDocumentSerializer,
    GenerateDocumentSerializer,
)
from .services import DocumentGenerationError, generate_document


class GeneratedDocumentViewSet(ModelViewSet):

    queryset = GeneratedDocument.objects.select_related(
        "institution",
        "template",
        "created_by",
    ).all()

    serializer_class = GeneratedDocumentSerializer

    filterset_fields = [
        "institution",
        "template",
        "status",
    ]

    search_fields = [
        "title",
        "consecutive",
        "institution__name",
    ]

    ordering_fields = [
        "title",
        "created_at",
        "status",
    ]

    ordering = ["-created_at"]

    def perform_create(self, serializer):
        document = serializer.save(
            created_by=self.request.user
            if self.request.user.is_authenticated
            else None
        )

        record_event(
            user=self.request.user,
            action="document.created",
            entity_type="GeneratedDocument",
            entity_id=document.pk,
            description=(
                f"Documento creado: {document.title}. "
                f"Institución: {document.institution.name}. "
                f"Plantilla: {document.template.name}. "
                f"Consecutivo: {document.consecutive or 'Sin consecutivo'}."
            ),
        )

    def perform_update(self, serializer):
        document = serializer.save()

        record_event(
            user=self.request.user,
            action="document.updated",
            entity_type="GeneratedDocument",
            entity_id=document.pk,
            description=(
                f"Documento actualizado: {document.title}. "
                f"Institución: {document.institution.name}. "
                f"Plantilla: {document.template.name}. "
                f"Consecutivo: {document.consecutive or 'Sin consecutivo'}."
            ),
        )

    @action(detail=False, methods=["post"], url_path="generate")
    def generate(self, request):

        input_serializer = GenerateDocumentSerializer(
            data=request.data
        )

        input_serializer.is_valid(raise_exception=True)

        values = input_serializer.validated_data
        template = values["template"]
        institution = values["institution"]

        try:
            document = generate_document(
                institution=institution,
                template_record=template,
                title=values.get("title", template.name),
                consecutive=values.get("consecutive", ""),
                data=values.get("data", {}),
                user=request.user,
            )

        except DocumentGenerationError as error:
            raise serializers.ValidationError({
                "template": str(error)
            }) from error

        record_event(
            user=request.user,
            action="document.generated",
            entity_type="GeneratedDocument",
            entity_id=document.pk,
            description=(
                f"Documento Word generado: {document.title}. "
                f"Institución: {document.institution.name}. "
                f"Plantilla: {document.template.name}. "
                f"Consecutivo: {document.consecutive or 'Sin consecutivo'}."
            ),
        )

        output_serializer = GeneratedDocumentSerializer(
            document,
            context=self.get_serializer_context(),
        )

        return Response(
            output_serializer.data,
            status=status.HTTP_201_CREATED,
        )

    @action(
        detail=True,
        methods=["get"],
        url_path="download",
    )
    def download(self, request, pk=None):

        document = self.get_object()

        if not document.output_file:
            raise NotFound(
                "Este documento todavía no tiene un archivo generado."
            )

        try:
            file_handle = document.output_file.open("rb")
        except (FileNotFoundError, OSError, ValueError) as error:
            raise NotFound(
                "No se encontró el archivo físico del documento."
            ) from error

        record_event(
            user=request.user,
            action="document.downloaded",
            entity_type="GeneratedDocument",
            entity_id=document.pk,
            description=(
                f"Documento descargado: {document.title}. "
                f"Institución: {document.institution.name}. "
                f"Consecutivo: {document.consecutive or 'Sin consecutivo'}."
            ),
        )

        filename = f"{slugify(document.title) or 'documento'}.docx"

        return FileResponse(
            file_handle,
            as_attachment=True,
            filename=filename,
            content_type=(
                "application/vnd.openxmlformats-officedocument."
                "wordprocessingml.document"
            ),
        )