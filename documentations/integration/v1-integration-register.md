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
- `SubjectAttendanceService` supports subject/session/date attendance with
  duplicate protection.
- `StatementImportService` extracts CSV payment candidates and requires an
  explicit finance approval before posting a payment.
- `DeviceAuthorization` and `SyncChange` enforce bounded offline expiry,
  revocation, and explicit server/device conflict records.
- Django `records` models now define tenant-owned students, teachers, subjects,
  enrollments, payments, and attendance, with initial uniqueness constraints
  and PostgreSQL RLS migration support.
- Academic years, terms, classes, assessments, and expenses now have tenant-
  owned models and RLS migrations as well.
- CRUD API routes now cover those academic and finance entities alongside the
  initial student, teacher, enrollment, payment, and attendance routes.
- Record API reads require `school.view`; mutations require the separate
  `records.manage` permission.
- Payment statement candidates now have a tenant-scoped backend model and API,
  defaulting to `pending_review` before finance approval.
- Approval is a separate idempotent endpoint requiring a student match; only
  that transition posts the authoritative payment record.
- Backend audit events now use a tenant-scoped hash chain with PostgreSQL RLS
  coverage and verification tests.
- Payment-candidate approval now records a backend audit event in the same
  transaction as the authoritative payment post.
- Authorized school users can inspect those tenant-scoped audit events through
  a read-only API endpoint.
- Authorized school users can load the same audit trail on demand in the React
  workspace, including action, entity, actor, and timestamp details.
- The React workspace now exposes on-demand collection browsing for all current
  school record, academic, attendance, and finance API collections.
- Users with `records.manage` can create students directly from the web
  workspace; the form uses the same CSRF-protected tenant API.
- Backend checks and migration-drift checks pass; 25 backend authentication/API
  tests pass on SQLite. PostgreSQL RLS execution still requires the configured
  non-owner PostgreSQL test environment.
- Tenant-scoped records endpoints are available for students, teachers,
  subjects, enrollments, payments, and attendance; the React workspace now
  loads student records through the authenticated API.
- Detail CRUD endpoints and approved-record import adapters now support the
  student, teacher, subject, enrollment, payment, and attendance migration
  path with tenant-scoped foreign-key resolution and duplicate-safe outcomes.
- Provider-neutral payment webhook and signed control-plane command boundaries
  now enforce replay windows, signatures, idempotency, and supported actions.
- Stripe and Paystack webhook envelopes now have tested normalization adapters
  into that provider-neutral payment contract; credentials and delivery remain
  deployment concerns.
- Encrypted backup artifacts now use authenticated Fernet encryption, and the
  offline synchronization queue persists pending/applied/conflict state with
  idempotent enqueue and retained conflict context.
- Verified control commands can now execute local license transitions and write
  corresponding audit events after tenant and signature validation.
- Control-command verification can persist signed-command receipts and reject
  replays after a process restart when a receipt store is configured.
- `DeviceRegistry` now persists tenant-scoped enrollment, revocation, and
  replacement records for offline authorization.
- Deployment profiles now validate LAN/VPN mode, supported VPN protocol,
  certificate-authority reference, and allowed service ports.
- Deployment profiles can now be written as reproducible installation
  artifacts, with a checked-in synthetic school-local example template.
- Account managers can create school-scoped administrator or staff accounts
  through the API with validated official positions, matching permission
  profiles, and password policy enforcement.
- The React workspace now exposes that account workflow to users with
  `accounts.manage`, including on-demand, category-matched permission-profile
  selection while keeping it hidden from other roles.
- Tenant-scoped delegation endpoints now create pending requests and support
  separate authorized approval or rejection through the existing governance
  rules; self-approval remains prohibited.
- Account creation and delegation lifecycle changes append hash-chained,
  tenant-scoped backend audit events within the same request transaction.
- Account managers can review pending delegation requests in the React
  workspace and approve or reject them through the protected API.
- The desktop V1 workspace now includes staff leave entitlements and requests,
  approval/rejection, benefit eligibility and contributions, and monthly
  payroll calculation with employee deductions and employer cost reporting.
- Backup keys now support versioned rotation/retirement, and settlement
  reconciliation flags duplicate, unpaid, and already-posted provider events.
- Backup key rings can be exported/imported only as encrypted escrow packages
  under a separately managed wrapping key.
- The RLS startup verifier now includes all six school-record tables; SQLite
  checks remain structural only and do not claim PostgreSQL runtime evidence.
- `bootstrap_demo_school` creates disposable synthetic backend data and a
  caller-supplied administrator password without committing credentials.
- Frontend tests: 2 passed; production build passed.
- Desktop suite: 177 passed, 12 subtests passed.
- Focused platform, staging, import, device, backup, and webhook suites pass.
- Ruff checks passed for the new platform layer and its tests.

## Not yet implemented

Live payment-provider credentials, webhook registration, and settlement
delivery; remote control-plane transport and hosted command delivery;
external key escrow custody and durable key-ring persistence; VPN and
certificate provisioning; manual desktop acceptance; and end-to-end web
workflows still require dedicated milestones. The local services above are
tested foundations, not a completed hosted production platform.
