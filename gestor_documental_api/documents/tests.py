from io import BytesIO
from tempfile import TemporaryDirectory

from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.test import TestCase, override_settings
from docx import Document
from PIL import Image
from rest_framework.test import APIClient

from identity.models import InstitutionalIdentity
from institutions.models import Institution
from templates_manager.models import DocumentCategory, DocumentTemplate
from .models import GeneratedDocument


class DocumentGenerationApiTests(TestCase):
    def setUp(self):
        self.media_directory = TemporaryDirectory()
        self.addCleanup(self.media_directory.cleanup)
        self.settings_override = override_settings(MEDIA_ROOT=self.media_directory.name)
        self.settings_override.enable()
        self.addCleanup(self.settings_override.disable)

        self.user = get_user_model().objects.create_user(
            username="actas-user",
            password="test-password",
        )
        self.institution = Institution.objects.create(name="Institución de prueba")
        self.category = DocumentCategory.objects.create(name="Actas")
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    def create_template(self, content, filename="acta.docx"):
        return DocumentTemplate.objects.create(
            name="Acta de reunión",
            code="ACTA-01",
            category=self.category,
            file=ContentFile(content, name=filename),
        )

    def create_docx(self, text):
        document = Document()
        document.add_paragraph(text)
        output = BytesIO()
        document.save(output)
        return output.getvalue()

    def create_png(self):
        image = Image.new("RGB", (10, 10), color="blue")
        output = BytesIO()
        image.save(output, format="PNG")
        return output.getvalue()

    def test_generate_renders_institution_and_case_data(self):
        template = self.create_template(
            self.create_docx("{{ institution.name }} - {{ data.meeting_date }}")
        )

        response = self.client.post(
            "/api/generated-documents/generate/",
            {
                "institution": self.institution.pk,
                "template": template.pk,
                "data": {"meeting_date": "2026-12-17"},
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201, response.data)
        generated = GeneratedDocument.objects.get(pk=response.data["id"])
        self.assertEqual(generated.status, "generated")
        self.assertEqual(generated.title, template.name)
        self.assertEqual(generated.data_snapshot["data"]["meeting_date"], "2026-12-17")
        with generated.output_file.open("rb") as output:
            rendered = Document(output)
        self.assertEqual(
            rendered.paragraphs[0].text,
            "Institución de prueba - 2026-12-17",
        )

    def test_generate_inserts_configured_institution_logo(self):
        InstitutionalIdentity.objects.create(
            institution=self.institution,
            logo=ContentFile(self.create_png(), name="logo.png"),
        )
        template = self.create_template(self.create_docx("{{ identity.logo }}"))

        response = self.client.post(
            "/api/generated-documents/generate/",
            {
                "institution": self.institution.pk,
                "template": template.pk,
                "data": {},
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201, response.data)
        generated = GeneratedDocument.objects.get(pk=response.data["id"])
        with generated.output_file.open("rb") as output:
            rendered = Document(output)
        self.assertEqual(len(rendered.inline_shapes), 1)

    def test_generate_rejects_non_docx_template(self):
        template = self.create_template(b"not a DOCX file")

        response = self.client.post(
            "/api/generated-documents/generate/",
            {
                "institution": self.institution.pk,
                "template": template.pk,
                "data": {},
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("DOCX válido", str(response.data))
        self.assertFalse(GeneratedDocument.objects.exists())
