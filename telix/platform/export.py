"""Allow-listed, checksummed export of non-secret school records."""

from __future__ import annotations

import hashlib
import json
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from telix.platform.tenancy import TenantContext


class SafeExportService:
    def __init__(self, source_directory: Path, tenant: TenantContext) -> None:
        self.source_directory = source_directory
        self.tenant = tenant

    def export(self, target: Path, allowed_files: tuple[str, ...]) -> Path:
        if not allowed_files or any(Path(name).name != name for name in allowed_files):
            raise ValueError("exports require a non-empty allow-list of simple filenames")
        manifest: dict[str, Any] = {
            "schema_version": 1,
            "tenant": self.tenant.as_dict(),
            "created_at": datetime.now(timezone.utc).isoformat(),
            "files": {},
        }
        target.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
            for name in allowed_files:
                source = self.source_directory / name
                if not source.is_file():
                    continue
                content = source.read_bytes()
                manifest["files"][name] = hashlib.sha256(content).hexdigest()
                archive.writestr(name, content)
            archive.writestr("manifest.json", json.dumps(manifest, indent=2))
        return target
