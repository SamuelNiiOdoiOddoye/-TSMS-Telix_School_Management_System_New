"""Validated school deployment profile data."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any
import json

from telix.platform.tenancy import TenantContext


@dataclass(frozen=True)
class DeploymentProfile:
    tenant: TenantContext
    data_directory: Path
    offline_hours: int
    backup_directory: Path
    network_mode: str = "lan"

    @classmethod
    def from_dict(cls, values: dict[str, Any]) -> "DeploymentProfile":
        tenant_values = values["tenant"]
        profile = cls(
            TenantContext.create(tenant_values["school_id"], tenant_values["school_slug"]),
            Path(values["data_directory"]).expanduser(), int(values["offline_hours"]),
            Path(values["backup_directory"]).expanduser(), str(values.get("network_mode", "lan")).casefold(),
        )
        if profile.offline_hours < 0 or profile.offline_hours > 168:
            raise ValueError("offline_hours must be between 0 and 168")
        if profile.network_mode not in {"lan", "vpn"}:
            raise ValueError("network_mode must be lan or vpn")
        return profile

    @classmethod
    def load(cls, path: Path) -> "DeploymentProfile":
        with path.open("r", encoding="utf-8") as source:
            return cls.from_dict(json.load(source))

    def as_dict(self) -> dict[str, Any]:
        return {
            "tenant": self.tenant.as_dict(), "data_directory": str(self.data_directory),
            "offline_hours": self.offline_hours, "backup_directory": str(self.backup_directory),
            "network_mode": self.network_mode,
        }
