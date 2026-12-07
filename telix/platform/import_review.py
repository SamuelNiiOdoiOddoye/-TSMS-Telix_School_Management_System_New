"""Review-first promotion of staged records into authoritative services."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any, Callable, Iterable

from telix.platform.audit import AuditLog
from telix.platform.staging import StagingBatch


class ImportStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    CONFLICT = "conflict"


@dataclass(frozen=True)
class ImportCandidate:
    index: int
    record: dict[str, Any]
    status: ImportStatus
    reason: str = ""


class ImportReviewService:
    """Detect duplicate keys before a human approves records for promotion."""

    def __init__(self, audit_log: AuditLog) -> None:
        self._audit_log = audit_log

    def preview(
        self,
        batch: StagingBatch,
        existing_keys: Iterable[str],
        key_field: str,
    ) -> list[ImportCandidate]:
        seen = {str(key).strip().casefold() for key in existing_keys}
        candidates: list[ImportCandidate] = []
        for index, record in enumerate(batch.records):
            key = str(record.get(key_field, "")).strip().casefold()
            if not key:
                candidates.append(
                    ImportCandidate(index, record, ImportStatus.CONFLICT, f"missing {key_field}")
                )
            elif key in seen:
                candidates.append(
                    ImportCandidate(index, record, ImportStatus.CONFLICT, "record already exists")
                )
            else:
                candidates.append(ImportCandidate(index, record, ImportStatus.PENDING))
                seen.add(key)
        self._audit_log.append(
            "import-service",
            "import.previewed",
            {"batch_id": str(batch.batch_id), "count": len(candidates)},
        )
        return candidates

    def promote(
        self,
        batch: StagingBatch,
        candidates: Iterable[ImportCandidate],
        persist: Callable[[dict[str, Any]], None],
        actor_id: str,
    ) -> int:
        approved = [
            candidate for candidate in candidates if candidate.status == ImportStatus.APPROVED
        ]
        for candidate in approved:
            persist(candidate.record)
        self._audit_log.append(
            actor_id, "import.promoted", {"batch_id": str(batch.batch_id), "count": len(approved)}
        )
        return len(approved)
