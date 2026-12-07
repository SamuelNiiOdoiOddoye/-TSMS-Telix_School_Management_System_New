"""Tamper-evident local audit events."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

from telix.platform.tenancy import TenantContext
from telix.storage.json_store import JsonStore


class AuditLog:
    def __init__(self, path: Path, tenant: TenantContext) -> None:
        self.path = path
        self.tenant = tenant

    def append(self, actor_id: str, action: str, details: dict[str, Any]) -> dict[str, Any]:
        events = JsonStore(self.path).load()
        previous_hash = events[-1]["event_hash"] if events else "GENESIS"
        event = {
            "event_id": str(uuid4()),
            "tenant": self.tenant.as_dict(),
            "actor_id": actor_id,
            "action": action,
            "details": details,
            "occurred_at": datetime.now(timezone.utc).isoformat(),
            "previous_hash": previous_hash,
        }
        event["event_hash"] = self._hash(event)
        JsonStore(self.path).save([*events, event])
        return event

    def verify(self) -> bool:
        previous_hash = "GENESIS"
        for event in JsonStore(self.path).load():
            if (
                event.get("tenant") != self.tenant.as_dict()
                or event.get("previous_hash") != previous_hash
            ):
                return False
            if event.get("event_hash") != self._hash(event):
                return False
            previous_hash = event["event_hash"]
        return True

    @staticmethod
    def _hash(event: dict[str, Any]) -> str:
        payload = {key: value for key, value in event.items() if key != "event_hash"}
        return hashlib.sha256(
            json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()
