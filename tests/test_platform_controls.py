from datetime import datetime, timedelta, timezone
from uuid import uuid4
import zipfile

import pytest

from telix.platform import TenantContext
from telix.platform.audit import AuditLog
from telix.platform.export import SafeExportService
from telix.platform.licensing import LicenseService, LicenseStatus


def test_license_grace_and_revocation_are_fail_closed(tmp_path):
    tenant = TenantContext.create(uuid4(), "school")
    now = datetime.now(timezone.utc)
    service = LicenseService(tmp_path / "license.json", tenant)
    service.activate("standard", now - timedelta(days=1), now + timedelta(days=1))
    assert service.load().effective_status(now) == LicenseStatus.GRACE
    assert service.transition(LicenseStatus.REVOKED).effective_status(now) == LicenseStatus.REVOKED
    with pytest.raises(ValueError):
        LicenseService(tmp_path / "license.json", TenantContext.create(uuid4(), "school")).load()


def test_audit_chain_detects_tampering(tmp_path):
    tenant = TenantContext.create(uuid4(), "school")
    log = AuditLog(tmp_path / "audit.json", tenant)
    log.append("admin", "license.activated", {"plan": "standard"})
    assert log.verify()
    records = (tmp_path / "audit.json").read_text(encoding="utf-8").replace("standard", "premium")
    (tmp_path / "audit.json").write_text(records, encoding="utf-8")
    assert not log.verify()


def test_export_contains_only_allowlisted_files_and_manifest(tmp_path):
    (tmp_path / "students.json").write_text("[]", encoding="utf-8")
    (tmp_path / "users.json").write_text("secret", encoding="utf-8")
    target = tmp_path / "export.zip"
    SafeExportService(tmp_path, TenantContext.create(uuid4(), "school")).export(
        target, ("students.json",)
    )
    with zipfile.ZipFile(target) as archive:
        assert set(archive.namelist()) == {"students.json", "manifest.json"}
