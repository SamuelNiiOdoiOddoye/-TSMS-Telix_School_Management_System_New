import hashlib
import hmac

import pytest

from telix.platform.control_plane import ControlCommand, ControlCommandVerifier, ControlPlaneError


def test_control_commands_are_signed_expiring_and_single_use():
    secret = b"control-secret"
    verifier = ControlCommandVerifier(secret)
    command = ControlCommand("cmd-1", "school-1", "suspend", 100)
    message = (
        f"{command.command_id}.{command.tenant_id}.{command.action}.{command.expires_at}".encode()
    )
    signature = hmac.new(secret, message, hashlib.sha256).hexdigest()
    assert verifier.verify(command, signature, now=99) == command
    with pytest.raises(ControlPlaneError):
        verifier.verify(command, signature, now=99)


def test_replay_receipts_survive_verifier_restart(tmp_path):
    secret = b"secret"
    command = ControlCommand("cmd-persisted", "school-1", "suspend", 100)
    message = (
        f"{command.command_id}.{command.tenant_id}.{command.action}.{command.expires_at}".encode()
    )
    signature = hmac.new(secret, message, hashlib.sha256).hexdigest()
    path = tmp_path / "control-receipts.json"
    ControlCommandVerifier(secret, path).verify(command, signature, now=100)
    restarted = ControlCommandVerifier(secret, path)
    with pytest.raises(ControlPlaneError, match="already been processed"):
        restarted.verify(command, signature, now=100)
    assert restarted.receipts()[0]["action"] == "suspend"
