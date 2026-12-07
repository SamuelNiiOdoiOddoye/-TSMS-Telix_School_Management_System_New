"""Validated backup restore built on safe export manifests."""

from __future__ import annotations

import hashlib
import json
import zipfile
from pathlib import Path

from telix.platform.tenancy import TenantContext


class BackupError(ValueError):
    """Raised when a backup cannot be safely verified or restored."""


class BackupService:
    def __init__(self, tenant: TenantContext) -> None:
        self.tenant = tenant

    def restore(self, archive_path: Path, target_directory: Path) -> tuple[str, ...]:
        try:
            with zipfile.ZipFile(archive_path) as archive:
                manifest = json.loads(archive.read("manifest.json"))
                if manifest["tenant"] != self.tenant.as_dict():
                    raise BackupError("backup belongs to another school")
                restored: list[str] = []
                for name, expected_hash in manifest["files"].items():
                    if Path(name).name != name or name == "manifest.json":
                        raise BackupError("backup contains an unsafe filename")
                    content = archive.read(name)
                    if hashlib.sha256(content).hexdigest() != expected_hash:
                        raise BackupError(f"checksum mismatch for {name}")
                    destination = target_directory / name
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    destination.write_bytes(content)
                    restored.append(name)
                return tuple(restored)
        except (KeyError, TypeError, ValueError, OSError, zipfile.BadZipFile, KeyError) as error:
            if isinstance(error, BackupError):
                raise
            raise BackupError("backup is invalid or unreadable") from error
