# Milestone 1 — Architecture and Foundation: Implementation Close-out

## Summary

Completed the parallel Django/DRF/PostgreSQL and React/TypeScript/Tailwind
foundation while retaining the legacy Tkinter/JSON application. Added
school-scoped session authentication, explicit permission profiles, mandatory
PostgreSQL RLS policies and runtime role verification, frontend login/workspace
flows, deployment scaffolding, CI, and migration-boundary documentation.

The four PostgreSQL-only RLS tests were run successfully against a disposable
local PostgreSQL 18 cluster. This is live database evidence, unlike the SQLite
fallback tests. The disposable cluster was stopped and deleted after the run.

## Upstream Artifacts Consumed

- none — no dependency artifacts provided

## Evidence Mapping

- none — no dependency artifacts provided

## Implementation and Security Notes

- PostgreSQL RLS is enabled and forced for the school, user, and permission
  profile tables with both `USING` and `WITH CHECK` rules. Tests assert
  default-deny behavior, tenant-separated reads, rejected cross-tenant writes,
  catalog policy state, and a non-superuser `NOBYPASSRLS` database role.
- The PostgreSQL session-context design is not protection against arbitrary
  SQL executed with the application credential; the documentation records this
  boundary and the need for SQL-injection and threat-model review.
- The React browser flows exercise health, CSRF/login/logout, school identity,
  and permission-profile endpoints. Browser/API results using SQLite do not
  establish RLS correctness.
- Docker Compose was not started locally: `docker` is not available on PATH.
  The PostgreSQL role bootstrap/Compose topology therefore still needs an
  environment-level deployment check.
- During live PostgreSQL verification, PostgreSQL correctly reported RLS
  violations with SQLSTATE `42501` (insufficient privilege), not
  `IntegrityError`. The test now asserts the general Django database error and
  the PostgreSQL SQLSTATE so it checks the actual policy rejection.

## Test Results

- Legacy suite — command: `python -m unittest discover -s tests -t .`
  - Passed: 147
  - Failed: 0
  - Skipped: 0
- Python checks — commands: `ruff check .`, `ruff format --check .`,
  `mypy telix`
  - Passed: all checks
  - Failed: 0
- Django SQLite backend — command: `python manage.py test`
  - Passed: 9
  - Failed: 0
  - Skipped: 4 (PostgreSQL-only RLS assertions)
- Live PostgreSQL backend — command: `python manage.py test tests -v 2`,
  run against a temporary PostgreSQL 18 cluster with an isolated
  `CREATEDB`, non-superuser, `NOBYPASSRLS` role
  - Passed: 13
  - Failed: 0
  - Skipped: 0
- Django configuration: `python manage.py check` passed and
  `python manage.py makemigrations --check --dry-run` reported no changes.
  One intentional warning is silenced: `auth.W004`, because email uniqueness
  is scoped per school and authentication always requires a school ID.
- Frontend — `npm ci` passed in `frontend/`; `npm test`: 2 passed;
  `npm run build`: passed; `npm audit --audit-level=low`: 0 vulnerabilities;
  `npm run test:e2e`: 5 passed.

## Audit Remediation Evidence

- The migration role was `telix_migrator`; schema migrations were applied with
  that role, while live runtime tests connected directly as `telix_app`.
- Live PostgreSQL 18 runtime-role tests: 4 passed. They verified role identity,
  non-superuser/NOBYPASSRLS attributes, non-owner table state, missing and invalid
  tenant context, same-school visibility, cross-school read isolation and
  cross-school write rejection. `verify_rls` also passed with `telix_app`.
- Django SQLite: 28 tests found, 21 passed and 7 PostgreSQL-only tests skipped.
  SQLite is not RLS verification.
- Password provisioning, permission override/delegation foundations and 25-minute
  session inactivity have local backend test coverage.

## Issues and Remaining Verification

- Docker Compose build/startup remains unverified because Docker is absent.
- PostgreSQL RLS integration passed locally on PostgreSQL 18. The configured
  PostgreSQL 17 CI job was not run locally; its remote execution remains
  separate evidence.
- Production readiness still requires approved TLS/deployment configuration,
  backup/restore and operational controls, representative school workflows,
  and independent security review.
