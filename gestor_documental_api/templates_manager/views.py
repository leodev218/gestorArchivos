
from rest_framework.viewsets import ModelViewSet
from rest_framework.filters import SearchFilter, OrderingFilter
from django_filters.rest_framework import DjangoFilterBackend

from .models import DocumentCategory, DocumentTemplate
from .serializers import (
    DocumentCategorySerializer,
    DocumentTemplateSerializer,
)


class DocumentCategoryViewSet(ModelViewSet):

    queryset = DocumentCategory.objects.all()

    serializer_class = DocumentCategorySerializer

    filter_backends = [
        DjangoFilterBackend,
        SearchFilter,
        OrderingFilter,
    ]

    filterset_fields = [
        "is_active",
    ]

    search_fields = [
        "name",
        "description",
    ]

    ordering_fields = [
        "name",
        "is_active",
    ]

    ordering = [
        "name",
    ]


class DocumentTemplateViewSet(ModelViewSet):

    queryset = DocumentTemplate.objects.select_related(
        "institution",
        "category",
        "created_by",
    ).all()

    serializer_class = DocumentTemplateSerializer

    filter_backends = [
        DjangoFilterBackend,
        SearchFilter,
        OrderingFilter,
    ]

    filterset_fields = [
        "institution",
        "category",
        "is_active",
    ]

    search_fields = [
        "name",
        "code",
        "description",
        "institution__name",
        "category__name",
    ]

    ordering_fields = [
        "name",
        "code",
        "version",
        "created_at",
    ]

    ordering = [
        "institution__name",
        "category__name",
        "name",
    ]

    def perform_create(self, serializer):
        serializer.save(
            created_by=self.request.user
            if self.request.user.is_authenticated
            else None
        )
