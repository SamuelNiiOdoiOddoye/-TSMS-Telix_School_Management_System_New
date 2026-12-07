"""Shared boundaries between the local desktop runtime and the web platform."""

from telix.platform.staging import JsonStagingService, StagingBatch, StagingError
from telix.platform.tenancy import TenantContext, TenantContextError
from telix.platform.licensing import LicenseRecord, LicenseService, LicenseStatus

__all__ = [
    "JsonStagingService",
    "StagingBatch",
    "StagingError",
    "TenantContext",
    "TenantContextError",
    "LicenseRecord",
    "LicenseService",
    "LicenseStatus",
]
