from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from telix.platform.devices import DeviceAuthorization
from telix.platform.sync import SyncConflict, SyncChange, reconcile
from telix.platform.tenancy import TenantContext


def test_device_offline_expiry_and_revocation_fail_closed():
    tenant = TenantContext.create(uuid4(), "school")
    now = datetime.now(timezone.utc)
    device = DeviceAuthorization.enroll(tenant, "Registrar laptop", now + timedelta(hours=1))
    assert device.can_operate(now)
    assert not device.revoke().can_operate(now)
    expired = DeviceAuthorization.enroll(tenant, "Old laptop", now - timedelta(seconds=1))
    assert not expired.can_operate(now)
    with pytest.raises(PermissionError):
        SyncChange.create(expired, "student", "STU-1", {})


def test_sync_reconciliation_surfaces_conflicts():
    tenant = TenantContext.create(uuid4(), "school")
    device = DeviceAuthorization.enroll(
        tenant, "Laptop", datetime.now(timezone.utc) + timedelta(hours=1)
    )
    change = SyncChange.create(device, "student", "STU-1", {"name": "Ama"})
    result = reconcile(change, {"name": "Esi"})
    assert isinstance(result, SyncConflict)
