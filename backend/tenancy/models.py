"""Tenant registry model for the independently deployed school platform."""

import uuid

from django.core.exceptions import ValidationError
from django.db import models


class School(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=180)
    slug = models.SlugField(max_length=80, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def clean(self) -> None:
        super().clean()
        if not self.name.strip():
            raise ValidationError({"name": "A school name is required."})
        if not self.slug.strip():
            raise ValidationError({"slug": "A school slug is required."})

    def __str__(self) -> str:
        return self.name
