"""Versioned backup keys with explicit rotation and retirement rules."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import json
from cryptography.fernet import Fernet


@dataclass(frozen=True)
class BackupKey:
    version: int
    material: bytes
    created_at: datetime
    retired_at: datetime | None = None


class BackupKeyRing:
    def __init__(self, initial_key: bytes | None = None) -> None:
        self._keys: dict[int, BackupKey] = {}
        self._current = 0
        self.rotate(initial_key)

    @property
    def current(self) -> BackupKey:
        return self._keys[self._current]

    def rotate(self, key: bytes | None = None) -> BackupKey:
        material = key or Fernet.generate_key()
        Fernet(material)
        if self._current:
            previous = self._keys[self._current]
            self._keys[self._current] = BackupKey(
                previous.version, previous.material, previous.created_at, datetime.now(timezone.utc)
            )
        self._current += 1
        current = BackupKey(self._current, material, datetime.now(timezone.utc))
        self._keys[self._current] = current
        return current

    def get(self, version: int) -> BackupKey:
        key = self._keys.get(version)
        if key is None:
            raise KeyError("backup key version was not found")
        return key

    def export_wrapped(self, wrapping_key: bytes) -> bytes:
        """Export key material encrypted under a separately managed escrow key."""
        cipher = Fernet(wrapping_key)
        payload = {
            "current": self._current,
            "keys": [
                {
                    "version": key.version,
                    "material": key.material.decode("ascii"),
                    "created_at": key.created_at.isoformat(),
                    "retired_at": key.retired_at.isoformat() if key.retired_at else None,
                }
                for key in self._keys.values()
            ],
        }
        return cipher.encrypt(json.dumps(payload, separators=(",", ":")).encode("utf-8"))

    @classmethod
    def import_wrapped(cls, wrapped: bytes, wrapping_key: bytes) -> "BackupKeyRing":
        cipher = Fernet(wrapping_key)
        payload = json.loads(cipher.decrypt(wrapped).decode("utf-8"))
        ring = cls.__new__(cls)
        ring._current = int(payload["current"])
        ring._keys = {}
        for raw in payload["keys"]:
            key = BackupKey(
                int(raw["version"]),
                raw["material"].encode("ascii"),
                datetime.fromisoformat(raw["created_at"]),
                datetime.fromisoformat(raw["retired_at"]) if raw["retired_at"] else None,
            )
            Fernet(key.material)
            ring._keys[key.version] = key
        if ring._current not in ring._keys:
            raise ValueError("wrapped key ring has no current key")
        return ring
