from uuid import uuid4

from telix.platform.backup import BackupService
from telix.platform.export import SafeExportService
from telix.platform.tenancy import TenantContext


def test_backup_restore_verifies_manifest_and_tenant(tmp_path):
    tenant = TenantContext.create(uuid4(), "school")
    source = tmp_path / "source"
    source.mkdir()
    (source / "students.json").write_text("[]", encoding="utf-8")
    archive = tmp_path / "backup.zip"
    SafeExportService(source, tenant).export(archive, ("students.json",))

    restored = tmp_path / "restored"
    assert BackupService(tenant).restore(archive, restored) == ("students.json",)
    assert (restored / "students.json").read_text(encoding="utf-8") == "[]"
