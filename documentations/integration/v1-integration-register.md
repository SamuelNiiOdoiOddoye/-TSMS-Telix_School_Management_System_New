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
- Desktop suite: 146 passed, 1 skipped, 12 subtests passed.
- Focused staging/storage suite: 8 passed.
- Ruff checks passed for the new platform layer and its tests.

## Not yet implemented

Student, teacher, academic, attendance, finance, audit, device, backup,
offline authorization, synchronization, licensing/subscription lifecycle,
payment grace periods, remote suspension/revocation, reinstatement, and safe
export workflows still require dedicated milestones. The merged backend
foundation does not claim those workflows are complete.
