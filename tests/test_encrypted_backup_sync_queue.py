from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from cryptography.fernet import Fernet

from telix.platform.backup import BackupError
from telix.platform.devices import DeviceAuthorization
from telix.platform.encrypted_backup import EncryptedBackupService
from telix.platform.export import SafeExportService
from telix.platform.sync import SyncChange, SyncQueue
from telix.platform.tenancy import TenantContext


def test_encrypted_backup_round_trip_and_wrong_key_rejection(tmp_path):
    tenant = TenantContext.create(uuid4(), "school")
    source = tmp_path / "source"
    source.mkdir()
    (source / "students.json").write_text("[]", encoding="utf-8")
    archive = tmp_path / "backup.zip"
    SafeExportService(source, tenant).export(archive, ("students.json",))
    encrypted = tmp_path / "backup.enc"
    key = Fernet.generate_key()
    service = EncryptedBackupService(tenant, key)
    service.encrypt(archive, encrypted)
    restored = tmp_path / "restored"
    assert service.restore(encrypted, tmp_path / "temporary.zip", restored) == ("students.json",)
    with pytest.raises(BackupError):
        EncryptedBackupService(tenant, Fernet.generate_key()).restore(
            encrypted, tmp_path / "bad.zip", tmp_path / "bad"
        )


def test_sync_queue_preserves_pending_and_terminal_states(tmp_path):
    tenant = TenantContext.create(uuid4(), "school")
    device = DeviceAuthorization.enroll(
        tenant, "Laptop", datetime.now(timezone.utc) + timedelta(hours=1)
    )
    change = SyncChange.create(device, "student", "STU-1", {"name": "Ama"})
    queue = SyncQueue(tmp_path / "queue.json")
    queue.enqueue(change)
    queue.enqueue(change)
    assert len(queue.pending()) == 1
    queue.mark(change.change_id, "applied")
    assert queue.pending() == []
    assert len(queue.records()) == 1


def test_sync_queue_retains_conflict_context(tmp_path):
    tenant = TenantContext.create(uuid4(), "school")
    device = DeviceAuthorization.enroll(
        tenant, "Laptop", datetime.now(timezone.utc) + timedelta(hours=1)
    )
    change = SyncChange.create(device, "student", "STU-1", {"name": "Ama"})
    queue = SyncQueue(tmp_path / "queue.json")
    queue.enqueue(change)
    queue.mark(
        change.change_id, "conflict", server_payload={"name": "Adwoa"}, reason="server changed"
    )
    assert queue.conflicts()[0]["server_payload"] == {"name": "Adwoa"}
