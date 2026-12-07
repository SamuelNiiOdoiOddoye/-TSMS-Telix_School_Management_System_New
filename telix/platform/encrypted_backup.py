"""Authenticated encryption for exported backup artifacts."""

from __future__ import annotations

from pathlib import Path

from cryptography.fernet import Fernet, InvalidToken

from telix.platform.backup import BackupError, BackupService
from telix.platform.tenancy import TenantContext


class EncryptedBackupService:
    def __init__(self, tenant: TenantContext, key: bytes) -> None:
        try:
            self._cipher = Fernet(key)
        except (TypeError, ValueError) as error:
            raise ValueError("backup key must be a valid Fernet key") from error
        self._backup = BackupService(tenant)

    def encrypt(self, archive_path: Path, encrypted_path: Path) -> Path:
        encrypted_path.parent.mkdir(parents=True, exist_ok=True)
        encrypted_path.write_bytes(self._cipher.encrypt(archive_path.read_bytes()))
        return encrypted_path

    def restore(
        self, encrypted_path: Path, temporary_archive: Path, target_directory: Path
    ) -> tuple[str, ...]:
        try:
            temporary_archive.parent.mkdir(parents=True, exist_ok=True)
            temporary_archive.write_bytes(self._cipher.decrypt(encrypted_path.read_bytes()))
            return self._backup.restore(temporary_archive, target_directory)
        except (InvalidToken, OSError, BackupError) as error:
            if isinstance(error, BackupError):
                raise
            raise BackupError("encrypted backup could not be authenticated or read") from error
        finally:
            temporary_archive.unlink(missing_ok=True)
