"""Device enrollment and bounded offline authorization."""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Callable, Any
from uuid import UUID, uuid4

from telix.platform.tenancy import TenantContext
from telix.storage.json_store import JsonStore


class DeviceStatus(str, Enum):
    ACTIVE = "active"
    REVOKED = "revoked"


@dataclass(frozen=True)
class DeviceAuthorization:
    device_id: UUID
    tenant: TenantContext
    label: str
    offline_until: datetime
    status: DeviceStatus = DeviceStatus.ACTIVE

    @classmethod
    def enroll(
        cls, tenant: TenantContext, label: str, offline_until: datetime
    ) -> "DeviceAuthorization":
        if not label.strip() or offline_until.tzinfo is None:
            raise ValueError("device label and timezone-aware offline expiry are required")
        return cls(uuid4(), tenant, label.strip(), offline_until)

    def can_operate(self, now: datetime | None = None) -> bool:
        return (
            self.status == DeviceStatus.ACTIVE
            and (now or datetime.now(timezone.utc)) <= self.offline_until
        )

    def revoke(self) -> "DeviceAuthorization":
        return replace(self, status=DeviceStatus.REVOKED)

    def as_dict(self) -> dict[str, Any]:
        return {
            "device_id": str(self.device_id),
            "tenant": self.tenant.as_dict(),
            "label": self.label,
            "offline_until": self.offline_until.isoformat(),
            "status": self.status.value,
        }


class DeviceRegistry:
    """Tenant-scoped durable device enrollment and replacement registry."""

    def __init__(self, path: Path, tenant: TenantContext) -> None:
        self._store = JsonStore(path)
        self.tenant = tenant

    def list(self) -> list[DeviceAuthorization]:
        devices = []
        for raw in self._store.load():
            device_tenant = TenantContext.create(
                raw["tenant"]["school_id"], raw["tenant"]["school_slug"]
            )
            if device_tenant != self.tenant:
                continue
            devices.append(
                DeviceAuthorization(
                    UUID(raw["device_id"]),
                    device_tenant,
                    raw["label"],
                    datetime.fromisoformat(raw["offline_until"]),
                    DeviceStatus(raw["status"]),
                )
            )
        return devices

    def enroll(self, label: str, offline_until: datetime) -> DeviceAuthorization:
        device = DeviceAuthorization.enroll(self.tenant, label, offline_until)
        self._store.save([*self._store.load(), device.as_dict()])
        return device

    def revoke(self, device_id: UUID) -> DeviceAuthorization:
        return self._replace(device_id, lambda device: device.revoke())

    def replace(self, device_id: UUID, label: str, offline_until: datetime) -> DeviceAuthorization:
        self.revoke(device_id)
        return self.enroll(label, offline_until)

    def _replace(
        self, device_id: UUID, transform: Callable[[DeviceAuthorization], DeviceAuthorization]
    ) -> DeviceAuthorization:
        records = self._store.load()
        for index, raw in enumerate(records):
            if raw.get("device_id") != str(device_id):
                continue
            device = DeviceAuthorization(
                UUID(raw["device_id"]),
                TenantContext.create(raw["tenant"]["school_id"], raw["tenant"]["school_slug"]),
                raw["label"],
                datetime.fromisoformat(raw["offline_until"]),
                DeviceStatus(raw["status"]),
            )
            if device.tenant != self.tenant:
                raise ValueError("device belongs to another school")
            updated = transform(device)
            records[index] = updated.as_dict()
            self._store.save(records)
            return updated
        raise KeyError("device was not found")
