"""Signed, replay-resistant remote control commands."""

from __future__ import annotations

import hashlib
import hmac
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from telix.storage.json_store import JsonStore


class ControlPlaneError(ValueError):
    """Raised when a remote command cannot be trusted."""


@dataclass(frozen=True)
class ControlCommand:
    command_id: str
    tenant_id: str
    action: str
    expires_at: int


class ControlCommandVerifier:
    def __init__(self, secret: bytes, receipt_path: Path | None = None) -> None:
        if not secret:
            raise ValueError("control-plane secret is required")
        self._secret = secret
        self._receipts = JsonStore(receipt_path) if receipt_path is not None else None
        self._seen: set[str] = {
            str(row.get("command_id")) for row in (self._receipts.load() if self._receipts else [])
        }

    def verify(
        self, command: ControlCommand, signature: str, now: int | None = None
    ) -> ControlCommand:
        current = int(time.time()) if now is None else now
        if command.expires_at < current:
            raise ControlPlaneError("control command has expired")
        if not command.command_id or not command.tenant_id:
            raise ControlPlaneError("control command identity is required")
        if command.action not in {"suspend", "revoke", "reinstate"}:
            raise ControlPlaneError("control command action is not supported")
        message = f"{command.command_id}.{command.tenant_id}.{command.action}.{command.expires_at}".encode()
        expected = hmac.new(self._secret, message, hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected, signature):
            raise ControlPlaneError("control command signature is invalid")
        if command.command_id in self._seen:
            raise ControlPlaneError("control command has already been processed")
        self._seen.add(command.command_id)
        if self._receipts is not None:
            records = self._receipts.load()
            records.append(
                {
                    "command_id": command.command_id,
                    "tenant_id": command.tenant_id,
                    "action": command.action,
                    "expires_at": command.expires_at,
                    "verified_at": current,
                }
            )
            self._receipts.save(records)
        return command

    def receipts(self) -> list[dict[str, Any]]:
        return self._receipts.load() if self._receipts is not None else []


class LicenseControlExecutor:
    """Apply verified commands locally and record the resulting action."""

    def __init__(
        self, verifier: ControlCommandVerifier, license_service: Any, audit_log: Any
    ) -> None:
        self._verifier = verifier
        self._license_service = license_service
        self._audit_log = audit_log

    def execute(self, command: ControlCommand, signature: str, now: int | None = None) -> Any:
        verified = self._verifier.verify(command, signature, now)
        if (
            verified.tenant_id != self._license_service.tenant.school_id.hex
            and verified.tenant_id != str(self._license_service.tenant.school_id)
        ):
            raise ControlPlaneError("control command tenant does not match local tenant")
        from telix.platform.licensing import LicenseStatus

        status = {
            "suspend": LicenseStatus.SUSPENDED,
            "revoke": LicenseStatus.REVOKED,
            "reinstate": LicenseStatus.ACTIVE,
        }[verified.action]
        record = self._license_service.transition(status)
        self._audit_log.append(
            "control-plane", f"license.{verified.action}", {"command_id": verified.command_id}
        )
        return record
