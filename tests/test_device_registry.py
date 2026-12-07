from datetime import datetime, timedelta, timezone
from uuid import uuid4

from telix.platform.devices import DeviceRegistry, DeviceStatus
from telix.platform.tenancy import TenantContext


def test_device_registry_persists_revocation_and_replacement(tmp_path):
    tenant = TenantContext.create(uuid4(), "school")
    registry = DeviceRegistry(tmp_path / "devices.json", tenant)
    first = registry.enroll("Registrar laptop", datetime.now(timezone.utc) + timedelta(hours=1))
    assert registry.revoke(first.device_id).status == DeviceStatus.REVOKED
    replacement = registry.replace(
        first.device_id, "Replacement laptop", datetime.now(timezone.utc) + timedelta(hours=2)
    )
    devices = registry.list()
    assert len(devices) == 2
    assert replacement.label == "Replacement laptop"
