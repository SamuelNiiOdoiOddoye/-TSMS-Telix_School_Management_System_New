"""Bounded offline queue records and explicit synchronization conflicts."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any
from uuid import UUID, uuid4

from telix.platform.devices import DeviceAuthorization


@dataclass(frozen=True)
class SyncChange:
    change_id: UUID
    device_id: UUID
    entity: str
    record_id: str
    payload: dict[str, Any]
    created_at: datetime

    @classmethod
    def create(cls, device: DeviceAuthorization, entity: str, record_id: str, payload: dict[str, Any], now: datetime | None = None) -> "SyncChange":
        if not device.can_operate(now):
            raise PermissionError("device is not authorized for offline changes")
        if not entity.strip() or not record_id.strip():
            raise ValueError("entity and record_id are required")
        return cls(uuid4(), device.device_id, entity.strip(), record_id.strip(), payload, now or datetime.now(timezone.utc))


@dataclass(frozen=True)
class SyncConflict:
    change: SyncChange
    reason: str
    server_payload: dict[str, Any]


def reconcile(change: SyncChange, server_payload: dict[str, Any] | None) -> SyncChange | SyncConflict:
    if server_payload is None:
        return change
    if server_payload == change.payload:
        return change
    return SyncConflict(change, "server record changed since device authorization", server_payload)
