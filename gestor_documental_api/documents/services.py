from io import BytesIO
from datetime import date, datetime, time
from pathlib import Path
from uuid import uuid4
from zipfile import BadZipFile, is_zipfile

from docx.opc.exceptions import PackageNotFoundError
from docxtpl import DocxTemplate, InlineImage
from jinja2 import TemplateError
from PIL import Image, UnidentifiedImageError
from docx.shared import Mm
from django.core.files.base import ContentFile
from django.db import models

from identity.models import InstitutionalIdentity
from .models import GeneratedDocument


IMAGE_EXTENSIONS = {".bmp", ".gif", ".jpeg", ".jpg", ".png", ".tif", ".tiff"}


class DocumentGenerationError(Exception):
    pass


def _model_data(instance):
    data = {}
    for field in instance._meta.concrete_fields:
        if field.is_relation:
            data[field.name] = getattr(instance, field.attname)
        elif isinstance(field, models.FileField):
            file_value = getattr(instance, field.name)
            data[field.name] = file_value.name if file_value else ""
        else:
            value = getattr(instance, field.name)
            data[field.name] = (
                value.isoformat()
                if isinstance(value, (date, datetime, time))
                else value
            )
    return data


def _inline_image(file_field, template, width_mm):
    if not file_field:
        return ""
    if Path(file_field.name).suffix.lower() not in IMAGE_EXTENSIONS:
        raise DocumentGenerationError(
            f"El archivo institucional '{file_field.name}' debe ser una imagen "
            "PNG, JPG, GIF, BMP o TIFF para insertarlo en la plantilla."
        )

    with file_field.open("rb") as source:
        image_bytes = source.read()

    try:
        with Image.open(BytesIO(image_bytes)) as image:
            image.verify()
    except (OSError, UnidentifiedImageError) as error:
        raise DocumentGenerationError(
            f"No se pudo leer la imagen institucional '{file_field.name}'."
        ) from error

    return InlineImage(template, BytesIO(image_bytes), width=Mm(width_mm))


def _template_context(institution, identity, template, data):
    identity_data = _model_data(identity) if identity else {}
    if identity:
        identity_data["logo"] = _inline_image(identity.logo, template, 25)
        identity_data["letterhead"] = _inline_image(identity.letterhead, template, 170)

    snapshot = {
        "institution": _model_data(institution),
        "identity": _model_data(identity) if identity else {},
        "data": data,
    }
    return {
        "institution": _model_data(institution),
        "identity": identity_data,
        "data": data,
    }, snapshot


def generate_document(*, institution, template_record, title, consecutive, data, user):
    if not template_record.file:
        raise DocumentGenerationError("La plantilla no tiene un archivo asociado.")

    with template_record.file.open("rb") as source:
        template_bytes = source.read()
    if not is_zipfile(BytesIO(template_bytes)):
        raise DocumentGenerationError("El archivo de plantilla no es un DOCX válido.")

    try:
        template = DocxTemplate(BytesIO(template_bytes))
    except (BadZipFile, PackageNotFoundError) as error:
        raise DocumentGenerationError(
            "No se pudo abrir la plantilla. Verifica que sea un archivo DOCX válido."
        ) from error

    identity = InstitutionalIdentity.objects.filter(institution=institution).first()
    context, snapshot = _template_context(institution, identity, template, data)
    try:
        template.render(context, autoescape=True)
    except TemplateError as error:
        raise DocumentGenerationError(
            f"Error al procesar las variables de la plantilla: {error}"
        ) from error

    output = BytesIO()
    template.save(output)

    document = GeneratedDocument(
        institution=institution,
        template=template_record,
        title=title,
        consecutive=consecutive,
        data_snapshot=snapshot,
        created_by=user,
        status="generated",
    )
    document.output_file.save(
        f"{uuid4().hex}.docx",
        ContentFile(output.getvalue()),
        save=False,
    )
    document.save()
    return document
