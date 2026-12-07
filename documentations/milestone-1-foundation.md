# Milestone 1 — Architecture and Foundation

## Status and migration boundary

Milestone 1 adds a separate web-platform foundation alongside the existing
Python/Tkinter application. The desktop entry points, domain services, JSON
files, and existing tests remain in place. Django does not import, rewrite, or
automatically migrate the desktop application's data.

The selected foundation is Django 5.2, Django REST Framework, PostgreSQL,
React/TypeScript, Tailwind CSS, and Docker Compose. This is the implementation
baseline for the school-local web foundation; it does not approve optional
Redis/Celery or a mobile client.

This milestone implements school identity, a custom school-scoped user,
session authentication, permission profiles, tenant-owned V1 school operations
APIs, PostgreSQL row-level security, frontend sign-in/workspace scaffolding,
and local container packaging. The operational API includes school
configuration, branches/departments, staff/employment, students/admissions and
status history, academics/enrollment, attendance, assessments/results, finance
and statements, secure document metadata, append-only audit events, device and
offline authorization metadata, and backup metadata. It does not import legacy
JSON data, store or serve document bytes, run backups, or implement V2
student/parent authentication or offline synchronization.

## Components and API contract

| Component | Location | Responsibility |
|---|---|---|
| Django project and settings | `backend/config/` | API startup, environment configuration, PostgreSQL selection |
| Tenant registry and request scope | `backend/tenancy/` | School identity, fail-closed RLS context, session-aware transaction |
| Identity and authorization | `backend/accounts/` | Custom user, credential backend, permission profiles, API permissions |
| School operations | `backend/schoolops/` | Tenant-owned V1 models, workflows, serializers, and permission-checked APIs |
| Web application | `frontend/` | React/TypeScript sign-in and school workspace shell, Tailwind styles |
| Local deployment | `docker-compose.yml`, `infrastructure/postgres/` | Isolated PostgreSQL roles, migrations, API and reverse proxy |

Versioned routes under `/api/v1/`:

| Method | Path | Access and result |
|---|---|---|
| `GET` | `/health/` | Public readiness probe; returns generic status only |
| `GET` | `/auth/csrf/` | Public CSRF token for same-origin session requests |
| `POST` | `/auth/login/` | CSRF-protected; requires `school_id`, email, password; returns public user/profile data |
| `POST` | `/auth/logout/` | Authenticated and CSRF-protected; clears the browser session |
| `GET` | `/auth/me/` | Authenticated; returns the caller's school-bound identity and permissions |
| `GET` | `/school/current/` | Authenticated; returns only the caller's school identity |
| `GET` | `/permission-profiles/` | Requires the explicit `accounts.manage` permission |

School operations are mounted under `/api/v1/`. Resource collections use
`GET`, `POST`, `PUT`, and `PATCH` unless identified as read-only:

| Domain | Resource paths |
|---|---|
| Configuration | `/school-configurations/`, `/branches/`, `/departments/` |
| Staff | `/staff/`, `/employment-history/` (read-only history) |
| Students | `/students/`, `/admissions/`, `/student-status-history/` (read-only history); `POST /admissions/{id}/accept/` creates the student and records the status transition |
| Academics | `/academic-years/`, `/terms/`, `/classes/`, `/subjects/`, `/teaching-assignments/`, `/enrollments/` |
| Attendance | `/attendance/`, `/subject-attendance/` |
| Assessments | `/assessments/`, `/assessment-results/` |
| Finance | `/fee-structures/`, `/student-charges/`, `/payments/`, `/payment-allocations/`, `/refunds/`, `/refund-allocations/`, `GET /finance/statements/?student_id={uuid}`, and statement import/review/post routes below |
| Metadata and operations | `/documents/` (metadata only), `/audit-records/` (read-only), `/devices/`, `/offline-authorizations/` (read-only list plus revoke action), `/offline-authorizations/issue/`, `/backups/` (read-only metadata) |

Each API requires an explicit domain permission: `{domain}.view` for reads
and `{domain}.manage` for writes. `bootstrap_school_admin` grants the initial
administrator the V1 domain permissions; staff profiles remain least
privileged. Deletes are not exposed by the resource APIs. Payment allocations
and refunds are transactional, and statements report both allocated amounts
and unallocated account credit.

Bank/mobile-money statement imports use finance permissions and are metadata
only: the private object bytes remain in private storage. Create an upload at
`POST /finance/statement-uploads/`, then submit extracted rows to
`POST /finance/statement-uploads/{id}/extract/`. Rows are normalized and
classified as matched, unmatched, ambiguous, or duplicate. A reviewer uses
`POST /finance/statement-transactions/{id}/review/` to confirm/correct a match,
then explicitly approves it at `/approve/`; approval alone does not create a
fee payment. A separate `/post/` action creates the `FeePayment` only for an
approved candidate. Imports must use the school's configured currency because
V1 fee payments do not carry a per-payment currency. The workflow never posts
automatically, and each state transition is recorded in the append-only audit
log.

Email uniqueness is scoped to a school. Login's school UUID chooses a credential
namespace; it does not grant access. The database RLS policy constrains the
school/user lookup, and the password must authenticate an active user in that
school. Invalid school/password responses intentionally share a generic message.
The browser uses Django's same-origin session cookie and CSRF protection; it
does not store a bearer token in browser storage.

## Identity and authorization

`accounts.User` uses a UUID, normalized email, Django password hashing, a school
foreign key, and a permission-profile relation. The two access categories are
`school_administrator` and `school_staff`. `official_position` is a separate
descriptive field; a custom title is accepted only for the `other` position.
Permission profiles hold explicit capability codes and must match both the
user's school and access category. Position labels do not grant permissions.
API permissions deny by default and check profile membership at the view boundary.

The initial administrator is created through
`python manage.py bootstrap_school_admin`. Password entry is hidden unless the
operator deliberately supplies the test/automation-only environment variable
`TELIX_BOOTSTRAP_ADMIN_PASSWORD`; do not set that variable for interactive
production bootstrap. The command refuses to overwrite an existing school.
The database migration user is not an application login identity.

## PostgreSQL row-level security

The `accounts.0002_enable_tenant_rls` migration enables and forces RLS on
`tenancy_school`, `accounts_permissionprofile`, and `accounts_user`.
`schoolops.0002_tenant_rls_integrity` enables and forces RLS on the
school-operations tables present at that migration, installs a tenant policy,
and adds same-school composite foreign keys for tenant-owned relationships.
`schoolops.0009_statement_workflow_tenant_rls` extends those controls to
statement uploads and candidate transactions added later. Each policy has both a
`USING` predicate and a `WITH CHECK` predicate. Missing context sees zero rows;
a cross-school insert or school reassignment is rejected. PostgreSQL and
SQLite migrations also reject audit-record updates/deletes; SQLite does not
provide tenant RLS.

For each PostgreSQL request, middleware starts an atomic transaction and sets
`app.tenant_id` with parameterized `set_config(..., true)`. The tenant comes
from Django's server-backed session before Django loads the session user; API
views then rebind it to the authenticated user's school. Transaction-local
state is cleared on transaction completion, so pooled connections cannot
retain a previous request's school. The login view uses the explicitly selected
school ID only to scope credential verification.

This session-context policy is a database-enforced boundary against missing
tenant filters and accidental cross-school ORM queries, not a defense against
arbitrary SQL execution using the application's database credential: a
compromised SQL session can change a custom PostgreSQL setting. All current
SQL uses the ORM or bound parameters; do not build query text from request
input, and require SQL-injection and threat-model review before production.

Runtime database credentials must be a non-superuser, `NOBYPASSRLS`, non-owner
role. The Compose bootstrap creates a separate non-superuser migration owner
and grants the runtime role only table DML and sequence access. `FORCE ROW LEVEL
SECURITY` covers the migration owner; PostgreSQL superusers and roles with
`BYPASSRLS` remain outside the boundary. The backend runs `verify_rls` before
serving requests and refuses to start if a tenant table, forced policy, or safe
runtime role is missing.

The PostgreSQL test suite checks catalog state for every tenant table,
default-deny behavior, isolation between schools, same-school foreign keys,
append-only audit enforcement, blocked cross-tenant inserts/updates, and
runtime-role privileges. SQLite deliberately skips those RLS tests and does
not prove tenant isolation.

## Local setup

Legacy desktop use remains unchanged. For the backend's local API smoke tests,
install the web extra and start Django with development settings (SQLite here
is for non-RLS local testing only):

```powershell
python -m pip install -e ".[web]"
Set-Location backend
$env:DJANGO_DEBUG = "1"
$env:DJANGO_SECRET_KEY = "local-development-only"
python manage.py migrate
python manage.py bootstrap_school_admin --school-name "Example School" `
  --school-slug example-school --email admin@example.invalid
python manage.py runserver
```

In another terminal, the React application can be started with:

```powershell
Set-Location frontend
npm ci
npm run dev
```

Vite proxies `/api/` to Django at `127.0.0.1:8000`. For the complete local
PostgreSQL deployment, copy `.env.example` to `.env`, replace every placeholder
with distinct URL-safe random values, then run `docker compose up --build`.
The reverse proxy binds the browser entry point to `127.0.0.1:8080`; the
database is not published to the host. Create the first school/admin only after
the migration service completes:

```powershell
docker compose run --rm backend python manage.py bootstrap_school_admin `
  --school-name "Example School" --school-slug example-school `
  --email admin@example.invalid
```

For production, place the deployment behind an approved TLS endpoint, set
`DJANGO_COOKIE_SECURE=1` and `DJANGO_SECURE_SSL_REDIRECT=1`, and ensure the
trusted TLS proxy overwrites forwarded-protocol headers. Configure trusted
hosts/origins and secret rotation, and review network, backup, restore,
monitoring, and operating-system controls. Compose is a repeatable local deployment foundation, not a complete
school production-hardening or VPN/backup solution.

## Verification commands

From the repository root:

```powershell
python -m unittest discover -s tests -t .
$env:DJANGO_DEBUG = "1"
$env:DJANGO_SECRET_KEY = "test-only"
python backend/manage.py check
Set-Location backend
python manage.py makemigrations --check --dry-run
python manage.py test tests
Set-Location ../frontend
npm ci
npm test
npm run build
npm run test:e2e
```

PostgreSQL RLS tests distinguish roles. Schema migrations run as
`telix_migrator`, a separate non-superuser migration owner. Runtime security
tests connect as `telix_app`, a non-owner `NOBYPASSRLS` role with only required
table and sequence privileges. CI creates this arrangement before migrations
and executes `verify_rls` and `tests.test_runtime_rls` using `telix_app`.
SQLite is only for development and application tests; it is not RLS evidence.

## Permission and password remediation

The relational `Permission` catalogue is authoritative. Migration 0005
migrates existing profile assignments and removes the legacy JSON permission
field. The foundation also contains explicit user grants/denials, school/class/subject/
branch/department scopes, responsibilities, and temporary/revocable delegation.
Effective-permission resolution starts deny-by-default, combines profile and
catalogue permissions, applies explicit denials, checks exact scope, and adds
only active non-revoked delegations. This is a foundation: complete user
management and approval workflows remain future work.

All custom-user provisioning uses Django's configured `validate_password()`
before `set_password()`. The bootstrap command is transactional and refuses
duplicate schools, duplicate slugs, weak passwords, incompatible positions and
missing non-interactive password configuration.

Session inactivity uses a 25-minute cookie and database-session expiration;
session activity renews expiration. Logout invalidates the session.

Effective permissions are resolved from the relational permission catalogue,
compatible responsibility profiles, scoped individual grants and approved
delegations. Explicit denials are subtracted last and therefore always win.
A delegation only grants access when the delegator is active and live authority
can establish the exact delegated permission and scope. Delegated permissions
cannot be re-delegated. Responsibility and direct profiles must match the
account category; PostgreSQL triggers reject incompatible relationships even
when Django model validation is bypassed.

The protected-table catalogue includes:
`tenancy_school`, `accounts_permissionprofile`, `accounts_user`,
`accounts_individualpermission`, `accounts_userresponsibility`,
`accounts_permissiondelegation`, and
`accounts_permissionprofile_permission_catalog`, plus every model table
registered by `schoolops`. `verify_rls` compares the complete set, forced RLS
state, exact policy expressions and runtime privileges.

Delegation approval is enforced twice: the application approval method checks
the actor's effective authority, and PostgreSQL migration 0009 rechecks the
active approver, school, independence and effective `accounts.manage` permission
on direct inserts and updates. The trigger also rejects invalid scopes and
self/delegate approval bypasses. Role membership verification is recursive,
so indirect membership in superuser or `BYPASSRLS` roles is rejected.

## Documentation references

- [Django 5.2 installation and Python support](https://docs.djangoproject.com/en/5.2/intro/install/)
- [Django REST Framework requirements](https://www.django-rest-framework.org/#requirements)
- [PostgreSQL row security policies](https://www.postgresql.org/docs/17/ddl-rowsecurity.html)

## Known gaps and release boundary

- The custom account bootstrap and read-only permission-profile endpoint are
  foundation controls; no user-management UI is included.
- Document bytes remain in a private storage service; this API stores only
  owner/checksum/storage metadata and never returns storage keys.
- Backup records describe runs performed by a trusted external backup runner;
  no backup, restore, or artifact-download operation is exposed here.
- Offline authorizations store token hashes, are short-lived and limited to
  approved scopes. V1 does not implement client synchronization or V2
  student/parent authentication.
- VPN, MFA, data import, and incident response require separate designs and
  validation.
- `SECRET_KEY`, role passwords, database credentials, allowed hosts, and trusted
  origins are deployment inputs. Never commit `.env` or use the example values.
- Production acceptance still requires live PostgreSQL verification, HTTPS,
  backup/restore, representative school workflows, and independent security
  review.
