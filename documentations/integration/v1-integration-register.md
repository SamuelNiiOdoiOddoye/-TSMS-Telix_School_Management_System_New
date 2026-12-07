# V1 Integration Register

## Current branch

`integration/v1-architecture` was created from `main` and contains a merge of
`origin/milestone-1/architecture-foundation`. Existing desktop history and
JSON-backed workflows remain intact.

## Verified in this change

- Django foundation merged under `backend/`, including school-scoped identity,
  permission profiles, transaction-local tenant context, and PostgreSQL RLS
  migrations.
- React sign-in/workspace scaffold and local deployment files retained from the
  Milestone 1 foundation.
- `telix.platform.TenantContext` normalizes and validates school identity for
  local services.
- `telix.platform.JsonStagingService` writes versioned, checksum-protected,
  tenant-scoped JSON import batches without making JSON authoritative for the
  server platform.
- `LicenseService` supports activation, expiry/grace evaluation, suspension,
  revocation, and reinstatement to an active state through explicit transitions.
- `AuditLog` provides a tenant-scoped hash chain for local administrative events.
- `SafeExportService` creates an allow-listed ZIP export with a tenant manifest
  and checksums, excluding unlisted files such as user credentials.
- `BackupService` verifies tenant identity, checksums, and archive filenames
  before restoring an export.
- Desktop suite: 146 passed, 1 skipped, 12 subtests passed.
- Focused staging/storage suite: 8 passed.
- Ruff checks passed for the new platform layer and its tests.

## Not yet implemented

Student, teacher, academic, attendance, device, offline
authorization, synchronization, payment-provider adapters, and remote control
plane integration still require dedicated milestones. The local licensing,
audit, and safe-export primitives do not by themselves constitute a hosted
payment or remote management service.
