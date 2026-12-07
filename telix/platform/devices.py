"""Device enrollment and bounded offline authorization."""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime, timezone
from enum import StrEnum
from uuid import UUID, uuid4

from telix.platform.tenancy import TenantContext


class DeviceStatus(StrEnum):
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
    def enroll(cls, tenant: TenantContext, label: str, offline_until: datetime) -> "DeviceAuthorization":
        if not label.strip() or offline_until.tzinfo is None:
            raise ValueError("device label and timezone-aware offline expiry are required")
        return cls(uuid4(), tenant, label.strip(), offline_until)

    def can_operate(self, now: datetime | None = None) -> bool:
        return self.status == DeviceStatus.ACTIVE and (now or datetime.now(timezone.utc)) <= self.offline_until

    def revoke(self) -> "DeviceAuthorization":
        return replace(self, status=DeviceStatus.REVOKED)

