"""Versioned, tenant-scoped JSON staging for desktop-to-platform imports."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

from telix.platform.tenancy import TenantContext
from telix.storage.json_store import JsonStore


class StagingError(ValueError):
    """Raised when a staging batch is invalid or belongs to another school."""


@dataclass(frozen=True)
class StagingBatch:
    batch_id: UUID
    tenant: TenantContext
    entity: str
    records: tuple[dict[str, Any], ...]
    created_at: datetime
    checksum: str
    schema_version: int = 1

    def as_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "batch_id": str(self.batch_id),
            "tenant": self.tenant.as_dict(),
            "entity": self.entity,
            "records": list(self.records),
            "created_at": self.created_at.isoformat(),
            "checksum": self.checksum,
        }


class JsonStagingService:
    """Write and read import batches without making JSON the server authority."""

    def __init__(self, directory: Path) -> None:
        self.directory = directory

    def stage(
        self,
        tenant: TenantContext,
        entity: str,
        records: list[dict[str, Any]],
    ) -> StagingBatch:
        normalized_entity = entity.strip().casefold()
        if not normalized_entity or any(
            character not in "abcdefghijklmnopqrstuvwxyz0123456789-_"
            for character in normalized_entity
        ):
            raise StagingError(
                "entity must contain only letters, numbers, hyphens, and underscores."
            )
        if any(not isinstance(record, dict) for record in records):
            raise StagingError("staging records must be JSON objects.")
        created_at = datetime.now(timezone.utc)
        checksum = self._checksum(records)
        batch = StagingBatch(
            uuid4(), tenant, normalized_entity, tuple(records), created_at, checksum
        )
        target = self.directory / tenant.school_slug / f"{batch.batch_id}.json"
        JsonStore(target).save([batch.as_dict()])
        return batch

    def load(self, tenant: TenantContext, batch_id: UUID | str) -> StagingBatch:
        try:
            normalized_batch_id = UUID(str(batch_id))
        except (ValueError, TypeError, AttributeError) as error:
            raise StagingError("batch_id must be a valid UUID.") from error
        source = self.directory / tenant.school_slug / f"{normalized_batch_id}.json"
        records = JsonStore(source).load()
        if len(records) != 1:
            raise StagingError("staging batch must contain exactly one envelope.")
        envelope = records[0]
        try:
            stored_tenant = TenantContext.create(
                envelope["tenant"]["school_id"], envelope["tenant"]["school_slug"]
            )
            batch = StagingBatch(
                UUID(envelope["batch_id"]),
                stored_tenant,
                envelope["entity"],
                tuple(envelope["records"]),
                datetime.fromisoformat(envelope["created_at"]),
                envelope["checksum"],
                int(envelope["schema_version"]),
            )
        except (KeyError, TypeError, ValueError) as error:
            raise StagingError("staging batch envelope is invalid.") from error
        if batch.tenant != tenant or batch.batch_id != normalized_batch_id:
            raise StagingError("staging batch does not belong to the requested school.")
        if batch.checksum != self._checksum(list(batch.records)):
            raise StagingError("staging batch checksum does not match its records.")
        return batch

    @staticmethod
    def _checksum(records: list[dict[str, Any]]) -> str:
        payload = json.dumps(records, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()
