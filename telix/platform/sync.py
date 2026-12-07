"""Bounded offline queue records and explicit synchronization conflicts."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

from telix.platform.devices import DeviceAuthorization
from telix.storage.json_store import JsonStore


@dataclass(frozen=True)
class SyncChange:
    change_id: UUID
    device_id: UUID
    entity: str
    record_id: str
    payload: dict[str, Any]
    created_at: datetime

    def as_dict(self, status: str = "pending") -> dict[str, Any]:
        return {
            "change_id": str(self.change_id),
            "device_id": str(self.device_id),
            "entity": self.entity,
            "record_id": self.record_id,
            "payload": self.payload,
            "created_at": self.created_at.isoformat(),
            "status": status,
        }

    @classmethod
    def create(
        cls,
        device: DeviceAuthorization,
        entity: str,
        record_id: str,
        payload: dict[str, Any],
        now: datetime | None = None,
    ) -> "SyncChange":
        if not device.can_operate(now):
            raise PermissionError("device is not authorized for offline changes")
        if not entity.strip() or not record_id.strip():
            raise ValueError("entity and record_id are required")
        return cls(
            uuid4(),
            device.device_id,
            entity.strip(),
            record_id.strip(),
            payload,
            now or datetime.now(timezone.utc),
        )


@dataclass(frozen=True)
class SyncConflict:
    change: SyncChange
    reason: str
    server_payload: dict[str, Any]


def reconcile(
    change: SyncChange, server_payload: dict[str, Any] | None
) -> SyncChange | SyncConflict:
    if server_payload is None:
        return change
    if server_payload == change.payload:
        return change
    return SyncConflict(change, "server record changed since device authorization", server_payload)


class SyncQueue:
    """Durable, idempotent local queue that retains terminal outcomes."""

    def __init__(self, path: Path) -> None:
        self._store = JsonStore(path)

    def enqueue(self, change: SyncChange) -> None:
        records = self._store.load()
        if any(record.get("change_id") == str(change.change_id) for record in records):
            return
        records.append(change.as_dict())
        self._store.save(records)

    def pending(self) -> list[dict[str, Any]]:
        return [record for record in self._store.load() if record.get("status") == "pending"]

    def records(self) -> list[dict[str, Any]]:
        """Return a snapshot of pending and terminal records for reconciliation."""
        return self._store.load()

    def conflicts(self) -> list[dict[str, Any]]:
        return [record for record in self._store.load() if record.get("status") == "conflict"]

    def mark(
        self,
        change_id: UUID,
        status: str,
        *,
        server_payload: dict[str, Any] | None = None,
        reason: str | None = None,
    ) -> None:
        if status not in {"applied", "conflict", "rejected"}:
            raise ValueError("invalid sync queue status")
        records = self._store.load()
        target = str(change_id)
        for record in records:
            if record.get("change_id") == target:
                record["status"] = status
                if server_payload is not None:
                    record["server_payload"] = server_payload
                if reason is not None:
                    record["reason"] = reason
                self._store.save(records)
                return
        raise KeyError("sync change was not found")
