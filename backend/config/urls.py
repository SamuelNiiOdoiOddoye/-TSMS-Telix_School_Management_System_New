"""Versioned API routes for the school-local backend."""

from django.urls import include, path

urlpatterns = [
    path("api/v1/", include("accounts.urls")),
    path("api/v1/records/", include("records.urls")),
]
