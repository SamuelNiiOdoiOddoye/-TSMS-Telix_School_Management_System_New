"""Versioned backup keys with explicit rotation and retirement rules."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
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
            self._keys[self._current] = BackupKey(previous.version, previous.material, previous.created_at, datetime.now(timezone.utc))
        self._current += 1
        current = BackupKey(self._current, material, datetime.now(timezone.utc))
        self._keys[self._current] = current
        return current

    def get(self, version: int) -> BackupKey:
        key = self._keys.get(version)
        if key is None:
            raise KeyError("backup key version was not found")
        return key
