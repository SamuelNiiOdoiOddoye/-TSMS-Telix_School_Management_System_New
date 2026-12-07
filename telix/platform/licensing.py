"""Offline-verifiable subscription licensing state transitions."""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

from telix.platform.tenancy import TenantContext
from telix.storage.json_store import JsonStore


class LicenseStatus(str, Enum):
    ACTIVE = "active"
    GRACE = "grace"
    EXPIRED = "expired"
    SUSPENDED = "suspended"
    REVOKED = "revoked"


@dataclass(frozen=True)
class LicenseRecord:
    license_id: UUID
    tenant: TenantContext
    plan: str
    expires_at: datetime
    grace_until: datetime
    status: LicenseStatus = LicenseStatus.ACTIVE
    version: int = 1
    updated_at: datetime | None = None

    def effective_status(self, now: datetime | None = None) -> LicenseStatus:
        current = now or datetime.now(timezone.utc)
        if self.status in {LicenseStatus.SUSPENDED, LicenseStatus.REVOKED}:
            return self.status
        if current <= self.expires_at:
            return LicenseStatus.ACTIVE
        if current <= self.grace_until:
            return LicenseStatus.GRACE
        return LicenseStatus.EXPIRED

    def as_dict(self) -> dict[str, Any]:
        return {
            "license_id": str(self.license_id),
            "tenant": self.tenant.as_dict(),
            "plan": self.plan,
            "expires_at": self.expires_at.isoformat(),
            "grace_until": self.grace_until.isoformat(),
            "status": self.status.value,
            "version": self.version,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class LicenseService:
    """Persist and apply fail-closed license transitions for one school."""

    def __init__(self, path: Path, tenant: TenantContext) -> None:
        self.path = path
        self.tenant = tenant

    def save(self, license_record: LicenseRecord) -> LicenseRecord:
        if license_record.tenant != self.tenant:
            raise ValueError("license belongs to another school")
        JsonStore(self.path).save([license_record.as_dict()])
        return license_record

    def load(self) -> LicenseRecord | None:
        records = JsonStore(self.path).load()
        if not records:
            return None
        raw = records[0]
        try:
            tenant = TenantContext.create(raw["tenant"]["school_id"], raw["tenant"]["school_slug"])
            record = LicenseRecord(
                UUID(raw["license_id"]),
                tenant,
                raw["plan"],
                datetime.fromisoformat(raw["expires_at"]),
                datetime.fromisoformat(raw["grace_until"]),
                LicenseStatus(raw["status"]),
                int(raw["version"]),
                datetime.fromisoformat(raw["updated_at"]) if raw.get("updated_at") else None,
            )
        except (KeyError, TypeError, ValueError) as error:
            raise ValueError("license record is invalid") from error
        if record.tenant != self.tenant:
            raise ValueError("license belongs to another school")
        return record

    def activate(self, plan: str, expires_at: datetime, grace_until: datetime) -> LicenseRecord:
        if expires_at.tzinfo is None or grace_until.tzinfo is None or grace_until < expires_at:
            raise ValueError("license dates must be timezone-aware and grace must follow expiry")
        return self.save(LicenseRecord(uuid4(), self.tenant, plan.strip(), expires_at, grace_until))

    def transition(self, status: LicenseStatus) -> LicenseRecord:
        record = self.load()
        if record is None:
            raise ValueError("cannot transition an unactivated license")
        if status not in {LicenseStatus.SUSPENDED, LicenseStatus.REVOKED, LicenseStatus.ACTIVE}:
            raise ValueError("unsupported manual license transition")
        updated = replace(
            record, status=status, version=record.version + 1, updated_at=datetime.now(timezone.utc)
        )
        return self.save(updated)
