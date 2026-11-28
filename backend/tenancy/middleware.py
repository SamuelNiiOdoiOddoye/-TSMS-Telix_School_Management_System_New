"""Request-scoped RLS context, established before session user loading."""

from __future__ import annotations

import uuid
from collections.abc import Callable
from typing import Any

from django.db import connection, transaction
from django.http import HttpRequest, HttpResponse

from tenancy.context import set_current_tenant


class TenantRLSMiddleware:
    """Bind the authenticated session's school to a PostgreSQL transaction.

    The value is read from Django's server-backed session, normalized as a UUID,
    and applied with `set_config(..., true)` within an atomic request. Invalid or
    missing context is explicitly cleared, so RLS defaults to deny.
    """

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        if connection.vendor != "postgresql":
            return self.get_response(request)

        session = getattr(request, "session", None)
        raw_tenant_id: Any = session.get("school_id") if session is not None else None
        try:
            tenant_id = uuid.UUID(str(raw_tenant_id)) if raw_tenant_id else None
        except (ValueError, TypeError, AttributeError):
            tenant_id = None

        with transaction.atomic():
            set_current_tenant(tenant_id)
            return self.get_response(request)
