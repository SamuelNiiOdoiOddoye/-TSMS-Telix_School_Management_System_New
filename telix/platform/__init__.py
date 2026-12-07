"""Shared boundaries between the local desktop runtime and the web platform."""

from telix.platform.staging import JsonStagingService, StagingBatch, StagingError
from telix.platform.tenancy import TenantContext, TenantContextError
from telix.platform.licensing import LicenseRecord, LicenseService, LicenseStatus
from telix.platform.backup import BackupError, BackupService
from telix.platform.devices import DeviceAuthorization, DeviceRegistry, DeviceStatus
from telix.platform.import_review import ImportCandidate, ImportReviewService, ImportStatus
from telix.platform.deployment import DeploymentProfile, NetworkSecurityProfile
from telix.platform.payments import (
    PaymentEvent,
    PaymentProviderPayloadAdapter,
    PaymentWebhookError,
    PaymentWebhookVerifier,
)
from telix.platform.control_plane import (
    ControlCommand,
    ControlCommandVerifier,
    ControlPlaneError,
    LicenseControlExecutor,
)
from telix.platform.encrypted_backup import EncryptedBackupService
from telix.platform.sync import SyncQueue
from telix.platform.keyring import BackupKey, BackupKeyRing
from telix.platform.settlement import SettlementException, SettlementMatch, SettlementReconciler

__all__ = [
    "JsonStagingService",
    "StagingBatch",
    "StagingError",
    "TenantContext",
    "TenantContextError",
    "LicenseRecord",
    "LicenseService",
    "LicenseStatus",
    "BackupError",
    "BackupService",
    "DeviceAuthorization",
    "DeviceStatus",
    "DeviceRegistry",
    "ImportCandidate",
    "ImportReviewService",
    "ImportStatus",
    "DeploymentProfile",
    "NetworkSecurityProfile",
    "PaymentEvent",
    "PaymentProviderPayloadAdapter",
    "PaymentWebhookError",
    "PaymentWebhookVerifier",
    "ControlCommand",
    "ControlCommandVerifier",
    "ControlPlaneError",
    "LicenseControlExecutor",
    "EncryptedBackupService",
    "SyncQueue",
    "BackupKey",
    "BackupKeyRing",
    "SettlementException",
    "SettlementMatch",
    "SettlementReconciler",
]
