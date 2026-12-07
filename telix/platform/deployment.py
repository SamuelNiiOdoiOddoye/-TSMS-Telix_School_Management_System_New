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
            Path(values["data_directory"]).expanduser(),
            int(values["offline_hours"]),
            Path(values["backup_directory"]).expanduser(),
            str(values.get("network_mode", "lan")).casefold(),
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
            "tenant": self.tenant.as_dict(),
            "data_directory": str(self.data_directory),
            "offline_hours": self.offline_hours,
            "backup_directory": str(self.backup_directory),
            "network_mode": self.network_mode,
        }

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self.as_dict(), indent=2) + "\n", encoding="utf-8")


@dataclass(frozen=True)
class NetworkSecurityProfile:
    mode: str
    vpn_protocol: str | None
    certificate_authority_path: Path | None
    allowed_service_ports: tuple[int, ...]

    @classmethod
    def from_dict(cls, values: dict[str, Any]) -> "NetworkSecurityProfile":
        mode = str(values.get("mode", "lan")).casefold()
        protocol = str(values["vpn_protocol"]).casefold() if values.get("vpn_protocol") else None
        ca_path = (
            Path(values["certificate_authority_path"]).expanduser()
            if values.get("certificate_authority_path")
            else None
        )
        ports = tuple(int(port) for port in values.get("allowed_service_ports", [8000]))
        if mode not in {"lan", "vpn"}:
            raise ValueError("network mode must be lan or vpn")
        if mode == "vpn" and protocol not in {"wireguard", "openvpn"}:
            raise ValueError("vpn mode requires wireguard or openvpn")
        if mode == "vpn" and ca_path is None:
            raise ValueError("vpn mode requires a certificate authority path")
        if any(port < 1 or port > 65535 for port in ports):
            raise ValueError("service ports must be valid TCP ports")
        return cls(mode, protocol, ca_path, ports)

    def as_dict(self) -> dict[str, Any]:
        return {
            "mode": self.mode,
            "vpn_protocol": self.vpn_protocol,
            "certificate_authority_path": str(self.certificate_authority_path)
            if self.certificate_authority_path
            else None,
            "allowed_service_ports": list(self.allowed_service_ports),
        }
