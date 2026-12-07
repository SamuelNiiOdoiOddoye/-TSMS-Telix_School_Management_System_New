"""Transaction-local PostgreSQL tenant context."""

from __future__ import annotations

import uuid

from django.db import connection


def set_current_tenant(tenant_id: uuid.UUID | str | None) -> None:
    """Set a fail-closed tenant key for the current transaction.

    `SET LOCAL` semantics prevent tenant state from leaking across reused
    connections. The parameter is bound by the driver, never interpolated.
    """
    if connection.vendor != "postgresql":
        return
    value = ""
    if tenant_id is not None:
        value = str(uuid.UUID(str(tenant_id)))
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT set_config('app.tenant_id', %s, true)",
            [value],
        )
