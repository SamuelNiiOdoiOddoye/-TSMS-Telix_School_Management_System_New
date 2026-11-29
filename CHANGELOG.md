# Changelog

Every change to this project is recorded here, newest first. Format: [Keep a Changelog](https://keepachangelog.com/). Versions follow `MAJOR.MINOR.PATCH`.

**How to add an entry:** add a new `## [version] - date` section at the top, group changes under *Added*, *Changed*, *Fixed*, *Removed* or *Security*, and say *why* when it is not obvious. If a change moves or renames files, add rows to a mapping table so nothing is lost.

## [Unreleased]

### Milestone 1 Final Remediation - 2026-11-29

#### Security and Authorization

- Corrected the protected-table runtime assertion to compare an explicit
  seven-table set with the live PostgreSQL catalogue instead of asserting a
  stale row count.
- Strengthened `verify_rls` to inspect exact tenant policy expressions and
  reject missing or additional policies.
- Effective permissions now subtract explicit denials after profile,
  responsibility, grant and delegation sources. Delegations require approval
  and live delegator authority; inactive, denied, out-of-scope and expired
  delegator authority no longer grants access.
- Responsibility profiles must match the user's account category and school;
  PostgreSQL triggers enforce direct and responsibility profile category
  compatibility.
- Conflicting individual grant/deny records are prevented by a database unique
  constraint independent of effect.
- Migration 0007 adds live-authority constraints and corrects the permission
  catalogue assignment RLS expression to include tenant context.
- Migration 0009 adds database-enforced delegation approval authority.
  Direct SQL and ORM updates cannot approve a delegation unless the approver is
  active, same-school, independent, and possesses effective `accounts.manage`
  authority within the delegated scope.
- `verify_rls` now recursively inspects PostgreSQL role memberships and rejects
  indirect privileged membership paths.
- Runtime RLS tests now include UPDATE and DELETE cases for the protected
  catalog and school tables, with cross-tenant INSERT assertions.

#### Testing and Infrastructure

- Live PostgreSQL 18: migrations 0001-0009 passed using `telix_migrator`;
  `verify_rls` passed using `telix_app`; 4 direct runtime-role RLS tests passed
  using `telix_app`.
- PostgreSQL integration suite: 27 tests executed, 26 passed and 1
  environment-specific SQLite fallback test skipped under PostgreSQL.
- Added database triggers for delegation self-approval prevention, scope
  validity, and account/responsibility profile compatibility.
- Legacy suite: 147 tests passed.
- Django suite: 36 tests found, 29 passed and 7 PostgreSQL-only tests skipped
  under SQLite.
- Frontend unit tests: 2 passed. Playwright: 5 passed. Production build passed.
- Docker Compose execution remains externally blocked because Docker is not
  available in this environment.
- Final remediated hosted run `46248606960` failed before steps in quality,
  PostgreSQL RLS, web-foundation and Docker-smoke jobs; no hosted test result
  is claimed.
- GitHub-hosted CI remains blocked until an account/runner execution exposes
  real job steps and logs.
  Final remediated run `46245312917` failed before steps in all quality,
  PostgreSQL, web-foundation and Docker-smoke jobs; no hosted test result is
  claimed.

### Milestone 1 Audit Remediation - 2026-11-28

#### Security

- PostgreSQL runtime verification now runs through the restricted `telix_app`
  role rather than the migration/test role. Live PostgreSQL 18 tests verified
  role attributes, table ownership, six tenant-protected tables, missing and
  invalid tenant context, cross-tenant reads, and rejected cross-tenant writes.
- Added RLS coverage for the permission override, responsibility and delegation
  foundation tables. `verify_rls` now requires the actual `telix_app` identity,
  NOBYPASSRLS/non-superuser attributes, separate table ownership and required
  table privileges.
- Added centralized Django password validation to the custom user manager and
  password-change method; provisioning now uses the validated manager path.
- Session inactivity is configured at 25 minutes and every authenticated
  request renews the session expiration.

#### Authorization

- Added a relational permission catalogue and explicit profile-to-permission
  relationships, plus individual grant/deny overrides, scope identifiers,
  multiple responsibilities and temporary/revocable delegation foundations.
- Effective permissions now combine profile, individual and active delegation
  assignments; explicit denies and scope mismatches deny access.

#### Backend and Database

- Strengthened bootstrap transactions and validation for duplicate identifiers,
  duplicate slugs, duplicate school-scoped emails, weak passwords and `Other`
  positions.
- Added migrations `0003_permission_foundation` and
  `0004_permission_foundation_rls`; existing migrations were not rewritten.

#### Testing

- Django SQLite suite: 28 tests executed, 21 passed and 7 PostgreSQL-only tests
  skipped. SQLite results are not RLS evidence.
- Live PostgreSQL 18 runtime-role suite: 3 tests passed as `telix_app`;
  `verify_rls` passed as `telix_app`.
- Playwright: 5 tests passed locally, including login, invalid login, logout,
  session invalidation, protected unauthenticated state and backend-unavailable
  behavior.
- Docker Compose startup remains unavailable locally because Docker is not
  installed. Hosted GitHub Actions run `46180433505` remains recorded as
  blocked/failed at job level with no executed steps exposed.
  Remediated push run `46183860829` also failed at job level before any steps
  were exposed in all quality, web and PostgreSQL jobs.

### Milestone 1 Architecture and Foundation - 2026-11-28

#### Added

- Added a parallel Django 5.2/DRF backend with a custom school-scoped user,
  password authentication, secure session/CSRF flow, two access categories,
  explicit permission profiles, and initial versioned API endpoints.
- Added PostgreSQL migrations with forced row-level security (`USING` and
  `WITH CHECK`) on school, user, and permission-profile tables; tenant context
  is parameterized and transaction-local, and runtime startup verifies that
  the database role cannot bypass RLS.
- Added a React/TypeScript/Tailwind sign-in and school workspace shell, plus
  frontend unit and browser-flow tests.
- Added PostgreSQL role bootstrap, separate non-superuser runtime/migration
  roles, Docker Compose packaging, and PostgreSQL RLS CI coverage.
- Added [Milestone 1 Architecture and Foundation](documentations/milestone-1-foundation.md)
  with endpoint contracts, run instructions, test evidence requirements, and
  explicit migration boundaries.

#### Changed

- Selected Django/DRF, PostgreSQL, React/TypeScript/Tailwind, and Compose for the
  Milestone 1 parallel web foundation; the legacy Tkinter/JSON app remains
  unchanged and is not replaced by this milestone.
- Updated the root and system-blueprint guides to distinguish the implemented
  web foundation from later school-workflow migrations and production readiness.

#### Testing

- Legacy desktop suite: `python -m unittest discover -s tests -t .` — 147 passed.
- Django SQLite suite: 13 tests discovered, 9 passed and 4 PostgreSQL-only
  tests skipped; SQLite is not evidence of RLS.
- PostgreSQL 18 integration suite: 13 passed against an isolated, disposable
  local cluster and a non-superuser `NOBYPASSRLS` migration/test role. This
  exercised catalog flags, fail-closed reads, cross-tenant read/write
  restrictions, and role privileges. The temporary cluster was stopped and
  removed after testing.
- Python quality checks: `ruff check .`, `ruff format --check .`, and
  `mypy telix` passed. Django checks and `makemigrations --check --dry-run`
  passed.
- Frontend: `npm ci`, `npm test` (2 passed), `npm run build`, `npm audit
  --audit-level=low` (0 vulnerabilities), and `npm run test:e2e` (3 passed).
- Docker Compose startup was not exercised because the Docker CLI is absent;
  PostgreSQL RLS was tested independently using the local PostgreSQL binaries.
  See the implementation report for command and environment details.

### Milestone 0 - 2026-11-28

#### Close-out

- Expanded the existing Milestone 0 audit report to an implementation-specific
  inventory covering all 85 Python source files under `telix/`, all 18 test
  modules, the application entry points, configuration, CI, documentation and
  JSON data handling.
- Corrected the test-count record: the original baseline was 145 passing tests;
  the latest pre-close-out result was 146, and close-out then reached 147 after
  adding direct thread exception fallback coverage.
- Added `tests/test_ui_smoke.py::ExceptionHookDiagnosticsTests.test_thread_exception_with_missing_values_uses_fallback_and_notification`.
  The test uses a compatible test double because `threading.ExceptHookArgs`
  constructor support differs across supported Python versions. It verifies the
  RuntimeError fallback, thread source, and user notification, and restores both
  global exception hooks in `finally`.
- No production exception-handling change was required.
- Corrected published commit references:
  `cae947d8f6956d9cc92cb566ed4507fed4838180` (code-quality implementation) and
  `48cdbd505afab6feea670e6445c1956a9ac4cbcf` (audit and migration
  documentation).
- Close-out implementation commits:
  `10fea4f01c53654162f55c4e93e9638abcd2041b` (thread-exception regression test)
  and `8ec9043e586a50f1866f91e301b3cfb60fb4b6df` (module inventory and close-out
  records).
- Local close-out validation was performed on Python 3.13.5. The independent
  Python 3.10/3.13 matrix run remains subject to actual remote job evidence.

#### Fixed

- Resolved mypy findings in application exception hooks and Tkinter window icon
  handling by guarding nullable exception values and avoiding direct dynamic
  Tk attribute declarations.
- Applied repository formatting to the remaining Ruff formatting findings.

#### Changed

- Added a reproducible Milestone 0 audit report covering the original 85-file
  application package, fixed V1 roles, JSON persistence, security boundaries, test baseline,
  dependencies and outstanding future work.
- Added a legacy JSON-to-PostgreSQL compatibility and migration-risk record,
  including explicit preservation requirements for student records and the
  legacy STUDENT account role.

#### Testing

- Original baseline: 145 passing unittest tests.
- Latest pre-close-out result: 146 passing unittest tests.
- Updated close-out result: 147 passing unittest tests after the
  thread-exception regression test was introduced.
- Locally verified on Python 3.13.5:
  `ruff check .` passed; `ruff format --check .` passed with 106 files
  formatted; `mypy telix` passed for all 85 source files; and
  `python -m unittest discover -s tests -t .` passed 147 tests.
- The independent thread test and the two-test exception-hook class both passed
  locally before the full suite.
- The GitHub Actions Python 3.10/3.13 matrix remains configured to execute the
  lint, formatting, type-check and unittest gates.
- GitHub Actions run `46175946881` for the final pushed head failed in both
  `quality (3.10)` and `quality (3.13)` jobs. GitHub exposed no executed steps,
  runner details or accessible logs, so neither individual gate result nor a
  root cause could be verified remotely. This is not represented as a passing
  3.10 or 3.13 run.
- Code-quality implementation commit:
  `cae947d8f6956d9cc92cb566ed4507fed4838180`.
- Audit and migration-documentation commit:
  `48cdbd505afab6feea670e6445c1956a9ac4cbcf`.

### Documentation

- Aligned root and role-specific documentation with the agreed target account model: School Administrator/School Staff access categories, separate official school positions, an Other/custom-title option, and independently configured permissions.
- Documented the distinction between internet loss with school LAN availability and full laptop isolation, including controlled local emergency re-authorization and configurable second-administrator approval.
- Marked subject-specific attendance and payment statement extraction as outstanding V1 requirements, distinct from the daily attendance and manual payment workflows currently implemented.
- Recorded the recommended Django/DRF, PostgreSQL, React/TypeScript, Tailwind, and Docker Compose direction as proposed pending final stack approval; Redis/Celery and mobile technology remain conditional.
- Expanded architecture inventory and migration artifacts to include authentication, user management, academic setup, assessments, attendance, and the actual current finance workflow.
- Corrected README internal anchors and clarified that operational log files may contain exception messages and tracebacks.
- Kept all changes documentation-only; the current STUDENT code role and related account workflows remain untouched for a separate implementation task.
- Completed the per-unit architecture inventory for all twelve current source units and corrected finance behaviour to reflect manual payment/expense CRUD and summaries; statement extraction remains unimplemented.
- Added current-code inventories for authentication, user management, academic setup, assessments, and daily attendance; kept target account, subject-attendance, statement-processing, and school-local requirements separate from current implementation.


### Added

- Opt-in local demo self-registration from the login screen. Registration
  validates identity/password input and assigns the fixed Teacher role.
- Read-only User Management access summaries rendered from the existing V1
  role capability sets.
- Fixed V1 local roles (`SUPER_ADMIN`, `ADMIN`, `TEACHER`,
  `FINANCE_OFFICER`, and `STUDENT`) with service-layer capability checks,
  role-specific student fields, and linked-student scoping for student reads.
- Repeatable development-only demo bootstrap with hidden, individually entered
  passwords and a synthetic student record; existing accounts are never reset.
- Super Admin/Admin User Management for account creation, role/contact updates,
  and activation controls, with Admin role boundaries and student-link checks.
- A portfolio-only synthetic Teacher account workflow using the documented
  development credential; existing account passwords are never reset.
- Role-scoped dashboard/report pages and service authorization regression tests.
- Academic-period score summaries in the Academic Records workflow, using the
  recorded year/term labels and stable catalog IDs for understandable history.
- Teacher-to-subject assignments by academic year, including validation,
  assignment maintenance, and deletion protection for referenced records.
- A Teacher Assignments subtab in Academic Setup and an ignored local JSON
  file for its records.
- Local Super Admin login/logout, in-memory authenticated sessions, account
  persistence, and salted `scrypt` password hashing.
- One-time administrator bootstrap via `python -m telix.bootstrap_admin`, with
  hidden password entry and protection against replacing an existing account.
- Authentication and session tests, plus UI smoke coverage for login, logout,
  and blocking the main application without an authenticated session.
- Basic attendance CRUD and history filters for date, student, and class, with
  status counts and an attendance percentage that excludes Excused records.
- Student payment and expense ledgers with Decimal-safe summaries for receipts,
  outstanding balances, retained overpayment credit, salaries, expenses, and
  profit/loss.
- Attendance and finance report tables, expanded dashboard financial metrics,
  and CSV export for displayed reports.
- Student Active/Inactive/Withdrawn status, status filtering and transition
  validation, expanded dashboard metrics, and student/teacher/academic/
  attendance/finance report filters.
- Shared table empty-state feedback and a UI smoke test for report rendering
  and filtering.
- Attendance linkage to the effective student enrollment and academic year;
  duplicate student/date entries and dates outside the valid enrollment period
  are rejected.
- New academic records can reference managed subjects, terms, and academic
  years by stable catalog ID; existing text-only records remain supported.
- Added configurable term/year grading profiles, weighted or unweighted
  assessment calculations, component-score CRUD, grade bands, and an Assessments tab.
- Added assessment component scores to Reports and CSV export.
- Added transfer/promotion and withdrawal operations that preserve enrollment
  history and update the enrollment collection in one save.
- Student removal now cleans linked enrollment, academic, assessment, and
  attendance records. The updates remain sequential across JSON files.
- Student deletion is prevented while linked payment history exists; remove
  or retain the payment records before deleting the student.
- Attendance service tests and a manual desktop acceptance workflow.

### Changed

- Added the `TELIX_ENABLE_DEMO_REGISTRATION=1` development opt-in; the service
  rejects self-registration when it is disabled.
- The authenticated desktop workspace now opens a role-specific set of tabs;
  the session uses the persisted account role rather than a login role selector.
- The User Management tab is visible only to Super Admins and Admins. Admins
  can manage only Teacher, Finance Officer, and Student accounts.
- Dashboard and report refreshes avoid reading unauthorized domains and expose
  finance salary totals without returning teacher personnel records.
- Registered an Attendance tab with record, update, delete, filter, and summary
  interactions.
- Registered an Assessments tab with grading-profile setup, score entry,
  updates, deletes, and grade calculation.
- Added transfer/promotion and withdrawal controls to the enrollment editor.
- Expanded the Finance tab for payment/expense maintenance and the Reports tab
  for attendance, finance, and CSV export.
- Added total expenses to the dashboard.
- Refreshed the README and manual acceptance checklist to reflect available
  lifecycle/status/report functionality without claiming the V1 phases complete.

### Fixed

- Preserved saved subject, term, and academic-year labels when editing an
  existing linked academic record, so catalog renames do not rewrite history.
- Labeled the class in academic reports as the student's current class, avoiding
  the implication that it is a historical enrollment snapshot.
- Prevented account updates from retaining stale student links or taking an
  email address already used by another account.

### Testing

- Added tests for demo registration enablement, validation, duplicate emails,
  role safety, persistence, and the login-screen registration dialog.
- Added checks that User Management capability summaries reflect the existing
  role definitions rather than custom per-user permissions.
- Added coverage for supported-role authentication, student account linkage,
  account bootstrap idempotency, service authorization, and cross-student data
  isolation.
- Added tests for account assignment boundaries, account activation, linked
  student lifecycle, duplicate email rejection, and portfolio bootstrap safety.
- Added teacher-assignment service coverage, assignment UI smoke coverage,
  malformed assignment-storage validation, and academic-history regression
  tests.


- Updated the README, manual acceptance checklist, and V1 overview with the
  opt-in registration flow and production-disable guidance.
- Updated the README, changelog, and manual acceptance checklist for teacher
  assignments, per-period academic summaries, and the remaining lifecycle
  timeline limitation.
- Documented V1 account management and the synthetic development-only Teacher
  portfolio credentials, including the production-use warning.

### Security

- Self-registration is opt-in and hardcodes the Teacher role; no caller-supplied
  role can grant Admin or Super Admin access.
- Self-registration reuses the existing password hashing and password policy.
- Rejects unknown persisted roles and student accounts without a linked record.
- Student logins fail safely when their linked student record is no longer
  present; demo setup refuses to bind an account to a non-synthetic ID collision.
- Protects the final active Super Admin from deactivation or demotion and
  prevents Admins from inspecting or managing Super Admin/Admin accounts.
- Enforces student ownership in service queries and narrows teacher/finance/
  student data returned by student reads.
- Added an ignore rule for the local attendance JSON file.
- Added ignore rules for local payment and expense JSON files.

---

## [1.2.0] - 2026-10-06: Academic setup foundation

This is an incremental V1.x delivery. It does not complete the V1.1 or V1.2
acceptance criteria.

### Added

- Managed class, subject, academic-year, and term catalogs with generated IDs,
  validation, JSON persistence, and a dedicated Academic Setup tab.
- Effective-dated student enrollments linked to explicit student, class, and
  academic-year IDs. Overlapping enrollments within an academic year are
  rejected; terms and enrollments must fit their academic year.
- Service tests for catalog uniqueness, date and relationship validation,
  enrollment history, and protected referenced records.

### Changed

- Student removal now also removes associated enrollment records, avoiding
  orphaned enrollments. As with the existing JSON workflow, these file updates
  are sequential and not one cross-file transaction.
- README now distinguishes current V1 capabilities, progressive V1.x work,
  and planned V2 platform capabilities. It documents the new Academic Setup
  workflow without claiming that all V1 requirements are complete.

### Security

- Added ignore rules for the new local classes, subjects, academic years,
  terms, and enrollment JSON files.

---

## [1.1.0] - 2026-10-05: Modular restructure

Goal: stop mixing responsibilities. Before this release one `SchoolManagementSystem` class built every screen and handled every button, and each `*Service` class also did file access, legacy-key conversion, validation and business rules. Now each module, class and function has one main job.

Record formats, file locations, validation rules, error messages and the screens themselves are **unchanged**.

### Changed

- **Project layout.** All code moved from the flat `ui/` folder (which also held non-UI code) into the `telix/` package with layered sub-packages: `core`, `storage`, `students`, `teachers`, `academics`, `finance`, `services`, `ui`.
- **Entry point.** Run `python main.py` (or `python -m telix`) instead of `python ui\main.py`. Imports are now absolute (`from telix.core.errors import ...`) so they no longer depend on the folder the app is started from.
- **Services split by responsibility.** `StudentService`, `TeacherService` and `AcademicRecordService` now only apply business rules. Their other jobs moved to `schema`, `normaliser`, `validator`, `rules`, `repository` modules in each record package.
- **Storage.** `JsonStore.save` was split into small steps (`_create_backup`, `_write_temporary_file`, `_discard`). A new generic `JsonRecordRepository` replaces three copies of "load, skip non-dicts, normalise".
- **User interface.** The single large `main.py` class became one class per tab (`DashboardTab`, `StudentsTab`, `TeachersTab`, `AcademicsTab`, `ReportsTab`, `FinanceTab`) on a common `BaseTab`. Tabs get what they need through a `TabContext` and no longer reach into each other. `app.py` only creates the window and registers the tabs.
- **Cross-record delete.** "Delete student and their academic records" is now its own workflow, `StudentRemovalService`, instead of a nested function inside the UI.
- **Dashboard and Finance.** Each tab now calculates and displays only its own figures. Previously one refresh method wrote into both tabs.
- **Reports tab** now refreshes its own class-filter list (it was previously updated as a side effect of refreshing students).
- **Duplicated code removed:** `_first_value` (was in two modules), the find-by-ID loops (were repeated in six places), the uniqueness-key tuple (was written twice), form/button/table construction (was repeated per tab), and the three separate load-and-normalise `list()` implementations.
- **Magic numbers named:** student and teacher age limits are now constants in their validators.
- `README.md` updated: run command, architecture, project structure, how to add a record type or screen, how to run tests.

### Added

- `tests/`: 40 `unittest` tests (standard library only) covering validators, helpers, JSON store, legacy-key normalising, all three services, the finance summary, and student removal. Run with `python -m unittest discover -s tests -t .`.
- `StudentService.exists()` (used by the academic records tab instead of an inline lambda).
- `core.search.find_index_by_id`, `core.numbers.as_amount`, `academics.defaults.default_academic_year`.
- `calculate_age` and an optional `today` argument on `validate_date_of_birth`, so age rules are testable on any date.
- This changelog.

### Fixed

- **Temp-file leak:** if saving failed while serialising (for example an unserialisable value), the temporary file beside the data file was left behind. It is now removed. (Covered by a test.)
- **Unhandled storage error on student delete:** the student delete flow looked up the record without catching `StorageError` (the teacher flow did). A corrupt file now shows the friendly message instead of an unhandled exception.
- **Crash on non-numeric stored amounts:** the Students and Teachers tables converted `fees` / `salary` with `float()` directly and would raise on a bad value in a record file. They now use the same tolerant conversion as the finance summary (unreadable values show as `GHS 0.00`).

### Removed

- The `ui/` folder (replaced by `telix/`; see the mapping below). Delete it after copying the new files.

### Where things went

| Old location | New location |
|---|---|
| `ui/main.py` (`SchoolManagementSystem`) | `main.py`, `telix/ui/app.py`, `telix/ui/tabs/*.py`, `telix/ui/theme.py`, `telix/ui/window.py`, `telix/ui/feedback.py`, `telix/ui/operations.py`, `telix/ui/widgets/*.py` |
| `ui/config.py` | `telix/config.py` |
| `ui/database.py` (`JsonStore`, `StorageError`) | `telix/storage/json_store.py`, `telix/core/errors.py` |
| `ui/utils.py` | `telix/core/errors.py` (`ValidationError`), `telix/core/text.py` (`clean_text`), `telix/core/identifiers.py` (`generate_id`), `telix/core/formatting.py` (`format_currency`), `telix/core/validators.py` (all `validate_*`, `require_fields`) |
| `ui/search.py` | `telix/core/search.py` |
| `ui/students.py` | `telix/students/{schema,normaliser,validator,repository,service}.py` |
| `ui/teachers.py` | `telix/teachers/{schema,normaliser,validator,repository,service}.py` |
| `ui/academic_records.py` | `telix/academics/{schema,normaliser,validator,rules,defaults,repository,service}.py` |
| `ui/finance.py` | `telix/finance/summary.py` |
| (new) | `telix/services/{container,student_removal}.py`, `telix/storage/repository.py`, `telix/core/numbers.py`, `tests/` |

### Action required by the project owner

1. **Apply the change in Git.** Copy the new files into the repository, delete the old `ui/` folder, then commit, for example:
   ```powershell
   git rm -r ui
   git add main.py telix tests README.md CHANGELOG.md
   git commit -m "refactor: split application into single-purpose modules"
   ```
2. **Stop tracking sensitive and generated files.** The public repository's file list shows `student_records.json` and a `__pycache__` folder at the top level. Run:
   ```powershell
   git rm --cached student_records.json
   git rm -r --cached __pycache__
   git commit -m "chore: stop tracking records and bytecode"
   ```
   If `student_records.json` ever held real names, phone numbers or emails, they remain in the Git history and on the public GitHub page until the history is rewritten (for example with `git filter-repo`). Treat that data as exposed.
3. **Run the app once on a real display** (`python main.py`) and click through each tab. The new tests cover all non-UI logic, and the UI wiring was exercised against a stand-in for Tkinter, but it has not been run on a real window yet.

### Known limitations (unchanged by this release)

- Deleting a student writes two files (academic records, then students). If the second write fails, the first stays applied. A database transaction in a later version removes this risk.
- Every `list()` call re-reads the whole JSON file; fine for a small school, not for large data.
- `Application Load Files/`, the `.docx`/`.md` planning documents and the `assets/` folder were not modified.

---

## [1.0.0] - before 2026-10-05: V1 desktop application

Recorded retrospectively from the README and the V1 task list.

- Tkinter desktop application with Dashboard, Students, Teachers, Academic Records, Reports and Finance tabs.
- JSON persistence with an automatic backup before every save and atomic file replacement.
- Validation for required fields, dates of birth and ages, phone numbers, emails, scores, and duplicate IDs.
- Search by Student ID or Teacher ID, class filter, delete confirmations, window icon.
- `.gitignore` entries for record files and backups.

## Documentation refresh — 2026-11-28

- Reconciled current desktop implementation documentation with the actual Tkinter, authentication, attendance, finance, JSON storage, logging, and diagnostics code.
- Corrected stale architecture assessment statements that described authentication, roles, attendance, and related modules as absent.
- Added current-system and audience-specific guides without changing the existing documentation directory structure.
- Added target architecture specifications for school-local deployment, security/RBAC, VPN and offline device management, backup/recovery, and release boundaries.
- Rewrote V1/V2 documentation to distinguish implemented desktop behaviour from approved target architecture and future capabilities.
- Expanded the manual acceptance checklist to cover diagnostics and clearly separate current-build tests from future platform acceptance.
