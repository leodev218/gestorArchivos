
from django.conf import settings
from django.db import models
from django.core.validators import FileExtensionValidator

from institutions.models import Institution


class DocumentCategory(models.Model):

    name = models.CharField(
        "Nombre de la categoría",
        max_length=120,
        unique=True
    )

    description = models.TextField(
        "Descripción",
        blank=True
    )

    is_active = models.BooleanField(
        "Activa",
        default=True
    )

    class Meta:
        verbose_name = "Categoría documental"
        verbose_name_plural = "Categorías documentales"
        ordering = ["name"]

    def __str__(self):
        return self.name


class DocumentTemplate(models.Model):

    institution = models.ForeignKey(
        Institution,
        on_delete=models.CASCADE,
        related_name="document_templates",
        verbose_name="Institución",
    )

    name = models.CharField(
        "Nombre de la plantilla",
        max_length=180
    )

    code = models.CharField(
        "Código de la plantilla",
        max_length=60
    )

    category = models.ForeignKey(
        DocumentCategory,
        on_delete=models.PROTECT,
        related_name="templates",
        verbose_name="Categoría"
    )

    file = models.FileField(
        "Archivo de plantilla Word",
        upload_to="templates/source/",
        validators=[
            FileExtensionValidator(
                allowed_extensions=["docx"]
            )
        ]
    )

    version = models.CharField(
        "Versión",
        max_length=30,
        default="1.0"
    )

    description = models.TextField(
        "Descripción",
        blank=True
    )

    is_active = models.BooleanField(
        "Activa",
        default=True
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Creada por"
    )

    created_at = models.DateTimeField(
        "Fecha de creación",
        auto_now_add=True
    )

    class Meta:
        verbose_name = "Plantilla documental"
        verbose_name_plural = "Plantillas documentales"
        ordering = ["institution__name", "category__name", "name"]

        constraints = [
            models.UniqueConstraint(
                fields=["institution", "code"],
                name="unique_template_code_per_institution"
            )
        ]

    def __str__(self):
        return f"{self.institution.name} - {self.code} - {self.name}"
