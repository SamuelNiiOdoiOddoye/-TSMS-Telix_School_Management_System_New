import hashlib
import hmac
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from telix.platform.audit import AuditLog
from telix.platform.control_plane import (
    ControlCommand,
    ControlCommandVerifier,
    LicenseControlExecutor,
)
from telix.platform.licensing import LicenseService, LicenseStatus
from telix.platform.tenancy import TenantContext


def test_verified_control_command_changes_license_and_audits(tmp_path):
    tenant = TenantContext.create(uuid4(), "school")
    license_service = LicenseService(tmp_path / "license.json", tenant)
    now = datetime.now(timezone.utc)
    license_service.activate("standard", now + timedelta(days=30), now + timedelta(days=37))
    audit = AuditLog(tmp_path / "audit.json", tenant)
    verifier = ControlCommandVerifier(b"secret")
    executor = LicenseControlExecutor(verifier, license_service, audit)
    command = ControlCommand("cmd-1", str(tenant.school_id), "suspend", 100)
    message = (
        f"{command.command_id}.{command.tenant_id}.{command.action}.{command.expires_at}".encode()
    )
    signature = hmac.new(b"secret", message, hashlib.sha256).hexdigest()
    assert (
        executor.execute(command, signature, now=99).effective_status(now)
        == LicenseStatus.SUSPENDED
    )
    assert audit.verify()
