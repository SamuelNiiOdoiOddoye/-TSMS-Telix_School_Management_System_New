# Milestone 0 Audit Report

## Scope and evidence

This report records the repository condition established for Milestone 0 on
2026-11-28. It describes inspected implementation and measured quality results,
not the future system described in the system blueprint.

## Repository baseline

- Current working branch: `milestone-0/audit-foundation`.
- Repository was clean before changes and the branch was created from local
  `main`.
- `main` was 7 commits behind `origin/main` at the start of the audit. The
  branches were inspected and the remote was fetched before creating the
  Milestone 0 branch.
- The repository contains 85 Python source files under `telix/`, 1 application
  entry module at `main.py`, 18 test modules, 145 tests in the original
  baseline, 146 tests in the latest pre-close-out result, and 147 tests in the
  verified close-out result, plus one GitHub Actions
  workflow.
- CI runs on `windows-latest` with Python 3.10 and 3.13 and executes Ruff,
  Ruff formatting, mypy, and unittest discovery.

## Architecture

The application is a local single-computer Python/Tkinter desktop system:

```text
Tkinter UI
  -> application services and authorization
  -> domain validation and rules
  -> JSON repositories
  -> per-file JSON files
```

The major modules are:

- `telix/ui`: login, application shell, tab screens, widgets, feedback and icon
  handling.
- `telix/authentication`: accounts, scrypt password hashing, sessions, fixed
  V1 roles and user management.
- `telix/students`: student schema, validation, repository and service rules.
- `telix/teachers`: teacher schema, validation, repository and service rules.
- `telix/academics`: records, assessment components, grading profiles,
  catalogs, enrollments and teacher assignments.
- `telix/attendance`: daily attendance repository, validation and service.
- `telix/finance`: payment/expense repository, ledger rules and summaries.
- `telix/reports`: CSV export.
- `telix/services`: service composition and cross-domain student removal.
- `telix/storage`: JSON read/write, temporary replacement and per-file backups.
- `telix/core`: shared validation, formatting, identifiers and errors.

## Module inventory

The counts below are an inventory of the implementation present on
2026-11-28, not a claim that package membership proves every behavior. The
current 85-file source count and 18 test modules were verified with repository
file listings. Primary test mappings are given where the suite establishes a
direct relationship; UI and cross-workflow modules may also be exercised by
additional smoke tests.

### Root modules and application entry points

| Module | Responsibility and interfaces | Persistence and test coverage |
|---|---|---|
| `main.py` | Public script entry point; delegates to `telix.ui.app.main`. | No persistence. Startup is covered indirectly by `tests/test_ui_smoke.py`. |
| `telix/__init__.py` | Package metadata and exported application version. | No persistence; direct tests not established. |
| `telix/__main__.py` | `python -m telix` entry point. | Delegates to the UI application; startup smoke coverage. |
| `telix/config.py` | Resolves application data, JSON and log/report directories, including environment overrides. | Filesystem configuration; no direct dedicated test established. |
| `telix/logging_config.py` | Configures logging and Tkinter, system and thread exception hooks; creates diagnostic reports. | Writes local issue logs/reports. Covered by `tests/test_ui_smoke.py::ExceptionHookDiagnosticsTests`. |
| `telix/bootstrap_admin.py` | Interactive, idempotent first-administrator bootstrap with hidden password entry. | Reads/writes the user JSON repository; `tests/test_bootstrap_admin.py`. |
| `telix/bootstrap_demo_accounts.py` | Development-only synthetic account bootstrap. | Uses the user repository and synthetic records; `tests/test_authentication.py`. |

### `telix/core`

| Module | Responsibility and interfaces | Persistence and test coverage |
|---|---|---|
| `telix/core/errors.py` | Defines validation, storage and authorization exception types. | No persistence; raised across domain and UI tests. |
| `telix/core/formatting.py` | Formats Decimal/currency values. | No persistence; `tests/test_core.py`, finance/UI tests. |
| `telix/core/identifiers.py` | Generates stable prefixed identifiers. | No persistence; `tests/test_core.py`. |
| `telix/core/numbers.py` | Parses and formats numeric values without permissive float coercion. | No persistence; `tests/test_core.py`, finance tests. |
| `telix/core/search.py` | Finds/filter-record helpers for IDs and class names. | Operates in-memory lists; `tests/test_core.py`. |
| `telix/core/text.py` | Cleans text and reads legacy record keys. | No persistence; normaliser/core tests. |
| `telix/core/validators.py` | Shared date, age, phone, email, amount and score validation. | No persistence; `tests/test_core.py` and domain validators. |
| `telix/core/__init__.py` | Package marker. | No direct test established. |

### `telix/storage`

| Module | Responsibility and interfaces | Persistence and test coverage |
|---|---|---|
| `telix/storage/json_store.py` | Loads/saves JSON, creates per-file backups, writes temporary files and replaces targets. | Local JSON persistence; `tests/test_json_store.py`. |
| `telix/storage/repository.py` | Generic JSON-record repository for list load/save and normalization. | Delegates to `JsonStore`; storage, student, teacher and academic tests. |
| `telix/storage/__init__.py` | Package marker. | No direct test established. |

### `telix/authentication`

| Module | Responsibility and interfaces | Persistence and test coverage |
|---|---|---|
| `telix/authentication/passwords.py` | Password policy, salted scrypt hashing and verification. | User JSON only through the repository; `tests/test_authentication.py`. |
| `telix/authentication/repository.py` | Loads and saves user accounts with JSON normalization. | `users.json`; authentication tests. |
| `telix/authentication/roles.py` | Fixed V1 role constants, authorization checks and capability summaries. | In-memory policy; `tests/test_authentication.py`, `test_v1_roles.py`, `test_user_management.py`. |
| `telix/authentication/service.py` | Login, logout, account CRUD and fixed service-level authorization. | Delegates to `UserRepository`; `tests/test_authentication.py`. |
| `telix/authentication/session.py` | Holds the current authenticated user and session state. | In memory; authentication/UI smoke tests. |
| `telix/authentication/user_management.py` | Account lifecycle and role/contact/activation management rules. | Uses `UserRepository`; `tests/test_user_management.py`. |
| `telix/authentication/__init__.py` | Package marker. | No direct test established. |

### `telix/students`

| Module | Responsibility and interfaces | Persistence and test coverage |
|---|---|---|
| `telix/students/schema.py` | Normalized student field/schema definitions. | Repository field format; `tests/test_students.py`. |
| `telix/students/normaliser.py` | Converts legacy and current student record keys. | `student_records.json`; `tests/test_normalisers.py`, `test_students.py`. |
| `telix/students/validator.py` | Validates student fields and status transitions. | No direct persistence; `tests/test_students.py`. |
| `telix/students/repository.py` | Loads, normalizes and saves student records. | `student_records.json`; `tests/test_students.py`, workflow tests. |
| `telix/students/service.py` | Student CRUD and status/business rules. | Repository-backed; `tests/test_students.py`, UI/workflow tests. |
| `telix/students/__init__.py` | Package marker. | No direct test established. |

### `telix/teachers`

| Module | Responsibility and interfaces | Persistence and test coverage |
|---|---|---|
| `telix/teachers/schema.py` | Teacher field/schema definitions. | `teacher_records.json`; `tests/test_teachers.py`. |
| `telix/teachers/normaliser.py` | Normalizes legacy/current teacher records. | `teacher_records.json`; `tests/test_normalisers.py`, `test_teachers.py`. |
| `telix/teachers/validator.py` | Teacher field and salary validation. | No direct persistence; `tests/test_teachers.py`. |
| `telix/teachers/repository.py` | Teacher JSON repository operations. | `teacher_records.json`; `tests/test_teachers.py`. |
| `telix/teachers/service.py` | Teacher CRUD and validation rules. | Repository-backed; `tests/test_teachers.py`, UI/workflow tests. |
| `telix/teachers/assignment_repository.py` | Normalizes and persists teacher-subject assignments. | Assignment JSON repository; `tests/test_teacher_assignments.py`. |
| `telix/teachers/assignment_service.py` | Assignment validation and maintenance. | Uses catalogs and teacher repository; `tests/test_teacher_assignments.py`. |
| `telix/teachers/__init__.py` | Package marker. | No direct test established. |

### `telix/academics`

| Module | Responsibility and interfaces | Persistence and test coverage |
|---|---|---|
| `telix/academics/normaliser.py` | Normalizes legacy academic record keys and values. | `academic_records.json`; `tests/test_normalisers.py`, `test_academics.py`. |
| `telix/academics/validator.py` | Validates academic record fields and managed catalog references. | Repository-backed rules; `tests/test_academics.py`. |
| `telix/academics/rules.py` | Academic uniqueness and cross-record existence rules. | In-memory/repository checks; `tests/test_academics.py`. |
| `telix/academics/repository.py` | Loads and saves academic records. | `academic_records.json`; `tests/test_academics.py`, workflows. |
| `telix/academics/service.py` | Academic-record CRUD and relationship rules. | Repository-backed; `tests/test_academics.py`. |
| `telix/academics/schema.py` | Academic record schema/field mapping. | Used by repository/service; `tests/test_academics.py`. |
| `telix/academics/defaults.py` | Calculates a default academic-year label. | No persistence; `tests/test_academics.py`. |
| `telix/academics/assessment_repository.py` | Persists assessment component scores. | Assessment JSON repository; `tests/test_assessments.py`. |
| `telix/academics/assessment_service.py` | Component CRUD and weighted/unweighted grading calculations. | Uses academic/student records; `tests/test_assessments.py`. |
| `telix/academics/structure_repository.py` | Persists classes, subjects, years and terms. | Dedicated structure JSON files; `tests/test_academic_structure.py`. |
| `telix/academics/structure_service.py` | Validates classes, subjects, academic periods and effective enrollments. | Repository-backed; `tests/test_academic_structure.py`. |
| `telix/academics/__init__.py` | Package marker. | No direct test established. |

### `telix/attendance`

| Module | Responsibility and interfaces | Persistence and test coverage |
|---|---|---|
| `telix/attendance/repository.py` | Loads and saves attendance records. | `attendance_records.json`; `tests/test_attendance.py`. |
| `telix/attendance/rules.py` | Validates status, duplicate dates and enrollment/date constraints. | In-memory/domain rules; `tests/test_attendance.py`. |
| `telix/attendance/service.py` | Attendance CRUD, filtering and summary calculations. | Repository-backed; `tests/test_attendance.py`, UI smoke/report tests. |
| `telix/attendance/__init__.py` | Package marker. | No direct test established. |

### `telix/finance`

| Module | Responsibility and interfaces | Persistence and test coverage |
|---|---|---|
| `telix/finance/repository.py` | Loads and saves payment and expense records. | Per-file payment/expense JSON; `tests/test_finance_ledger.py`. |
| `telix/finance/ledger_service.py` | Payment/expense CRUD, balance and ledger rules. | JSON repositories; `tests/test_finance_ledger.py`. |
| `telix/finance/summary.py` | Receipts, expense, salary and profit/loss summaries. | Derived in memory; `tests/test_finance_ledger.py`, UI/workflows. |
| `telix/finance/__init__.py` | Package marker. | No direct test established. |

### `telix/reports`

| Module | Responsibility and interfaces | Persistence and test coverage |
|---|---|---|
| `telix/reports/csv_export.py` | Writes displayed report records to CSV. | File export; `tests/test_csv_export.py`. |
| `telix/reports/__init__.py` | Package marker. | No direct test established. |

### `telix/services`

| Module | Responsibility and interfaces | Persistence and test coverage |
|---|---|---|
| `telix/services/container.py` | Composes repositories and services and applies session-based authorization context. | No own persistence; UI smoke and workflow tests. |
| `telix/services/student_removal.py` | Sequentially removes a student and linked records. | Cross-file JSON updates; `tests/test_workflows.py`. |
| `telix/services/__init__.py` | Package marker. | No direct test established. |

### `telix/ui`

| Module | Responsibility and interfaces | Persistence and test coverage |
|---|---|---|
| `telix/ui/app.py` | Builds the Tk root, login/application flow, service container and tab registration. | Reads application services/JSON through repositories; `tests/test_ui_smoke.py`. |
| `telix/ui/login.py` | Login and opt-in demo-registration dialogs. | Authentication repository; `tests/test_ui_smoke.py`, authentication tests. |
| `telix/ui/feedback.py` | Shared success/error/status presentation. | No persistence; UI smoke/domain tests. |
| `telix/ui/operations.py` | Runs UI operations and converts domain/storage exceptions into feedback. | No own persistence; UI smoke tests. |
| `telix/ui/theme.py` | Configures ttk style/theme settings. | No persistence; direct display smoke coverage. |
| `telix/ui/window.py` | Applies PNG/ICO icons with diagnostics. | Reads local assets; `tests/test_ui_smoke.py::WindowIconDiagnosticsTests`. |
| `telix/ui/tabs/base.py` | Shared tab context and base tab behavior. | Receives services/session; indirect UI tests. |
| `telix/ui/tabs/dashboard.py` | Dashboard metrics and role-visible summaries. | Derived from service/repositories; `tests/test_ui_smoke.py`. |
| `telix/ui/tabs/students.py` | Student CRUD and status UI. | Student service/repository; `tests/test_ui_smoke.py`. |
| `telix/ui/tabs/teachers.py` | Teacher maintenance UI. | Teacher service/repository; UI smoke/workflow tests. |
| `telix/ui/tabs/academics.py` | Academic records UI and legacy/current record handling. | Academic repository/service; UI smoke/workflow tests. |
| `telix/ui/tabs/academic_setup.py` | Catalog, enrollment and teacher-assignment setup editors. | Academic structure and teacher assignment repositories; `tests/test_academic_structure.py`, `test_teacher_assignments.py`. |
| `telix/ui/tabs/assessments.py` | Assessment profiles and component-score UI. | Assessment repositories/services; `tests/test_assessments.py`. |
| `telix/ui/tabs/attendance.py` | Daily attendance entry, history and summaries. | Attendance repository/service; `tests/test_attendance.py`, UI smoke. |
| `telix/ui/tabs/finance.py` | Payment/expense maintenance UI. | Finance repositories; `tests/test_finance_ledger.py`, UI smoke. |
| `telix/ui/tabs/reports.py` | Report filters, tables, summaries and CSV export. | Read-only repository views plus CSV export; `tests/test_ui_smoke.py`, `test_csv_export.py`. |
| `telix/ui/tabs/users.py` | Role-scoped account management and capability summaries. | User repository/service; `tests/test_user_management.py`, UI smoke. |
| `telix/ui/widgets/forms.py` | Reusable form fields and button/search row builders. | No persistence; indirect UI tests. |
| `telix/ui/widgets/tables.py` | Reusable ttk table construction and empty-state rendering. | No persistence; UI smoke tests. |
| `telix/ui/tabs/__init__.py` | Tab package marker. | No direct test established. |
| `telix/ui/widgets/__init__.py` | Widget package marker. | No direct test established. |
| `telix/ui/__init__.py` | UI package marker. | No direct test established. |

## Test inventory

The repository contains 18 test modules. The original baseline was 145 passing
tests. The latest pre-close-out result was 146, and the close-out thread
exception regression test brings the verified total to 147.

- `tests/test_academic_structure.py`: academic catalogs, periods, enrollments
  and structure validation.
- `tests/test_academics.py`: academic-record validation, CRUD and legacy/history
  behavior.
- `tests/test_assessments.py`: grading profiles, component scores and
  weighted/unweighted calculations.
- `tests/test_attendance.py`: attendance CRUD, duplicate/date rules and summary
  calculations.
- `tests/test_authentication.py`: login, password, role, session and account
  behavior.
- `tests/test_bootstrap_admin.py`: administrator bootstrap and idempotency.
- `tests/test_core.py`: shared identifiers, text, amounts, formatting and
  validators.
- `tests/test_csv_export.py`: report CSV output.
- `tests/test_finance_ledger.py`: payments, expenses, balances and summaries.
- `tests/test_json_store.py`: JSON load/save, backup, temporary replacement
  and storage errors.
- `tests/test_normalisers.py`: legacy-key normalization across domains.
- `tests/test_students.py`: student schema, status, repository and service
  behavior.
- `tests/test_teacher_assignments.py`: teacher-subject assignment rules and
  malformed storage handling.
- `tests/test_teachers.py`: teacher CRUD and validation.
- `tests/test_ui_smoke.py`: desktop startup, registered tabs, report rendering,
  icon diagnostics and exception hooks.
- `tests/test_user_management.py`: account lifecycle and role/account boundaries.
- `tests/test_v1_roles.py`: fixed-role capabilities and authorization scope.
- `tests/test_workflows.py`: cross-domain removal and workflow behavior.
- `tests/support.py`: shared test fixtures and service setup support.
  `support.py` is supporting test code rather than a separate test module.

## Functionality status

Implemented and covered by the existing suite include local authentication,
fixed role authorization, student/teacher maintenance, academic catalogs,
enrollment, teacher assignments, assessments and grading, daily attendance,
finance ledgers, reporting and CSV export.

Subject-specific attendance and bank/mobile-money payment statement extraction
remain unimplemented and are intentionally outside Milestone 0. The current
STUDENT account role remains present. Removing that role is a future code
change, while student records and their full lifecycle remain required V1 data.

## Initial quality findings

Before the Milestone 0 code correction:

- The original repository baseline passed 145 unittest tests.
- Ruff lint passed.
- Ruff formatting found five files requiring formatting.
- mypy found five errors in `logging_config.py`, `window.py` and `app.py`.

The mypy findings were corrected by using dynamic Tk attributes through
`getattr`/`setattr` and by guarding nullable thread and Tkinter callback
exception values. All three quality gates now pass:

- `ruff check .`: passed.
- `ruff format --check .`: passed.
- `mypy telix`: passed.
- `python -m unittest discover -s tests -t .`: 147 tests passed after the
  close-out thread-exception regression test was added.

The current close-out result must be read together with the actual local Python
version and GitHub Actions evidence. It does not use a local Python 3.13 run as
evidence for the Python 3.10 matrix job.

## Persistence and data integrity

Record JSON files and their backup files are stored beside each other in the
project directory. Operational application logs and issue reports are stored
under `LOCALAPPDATA`/platform application-data directories, or
`TELIX_APPDATA_DIR` when configured. This is consistent with the repository
configuration but must remain an explicit deployment consideration.

`JsonStore.save` performs:

1. parent-directory creation,
2. a pre-write copy of an existing file to `<name>.backup.json`,
3. temporary-file serialization and `fsync`,
4. atomic replacement of the target file.

Remaining limitations are not hidden: this is per-file protection, not a
database transaction or cross-file transaction; it provides no inter-process
file locking; restoration is not validated before use; backup retention is
uncontrolled; and JSON files are not encrypted at rest.

Malformed JSON is reported by `JsonStore` and the application asks for manual
backup restoration. The repository contains synthetic data under `test_files`;
the test suite uses temporary directories and fixtures where appropriate.

## Security findings

- Passwords use salted scrypt and password hashes are stored instead of plaintext
  passwords.
- Authentication rejects unknown persisted roles and student accounts without
  valid student links.
- The service layer enforces fixed V1 roles; UI tab visibility is not the
  authorization boundary.
- The last active Super Admin cannot be deactivated or demoted, and signed-in
  administrators cannot change or deactivate themselves.
- Student queries are scoped to the linked student ID.
- Logs and exception diagnostics may contain exception text and local paths.
  They are not audit trails and must be sanitized before sharing.
- JSON records are not encrypted and provide no protection from someone with
  operating-system access to the files.
- The local role model can be bypassed by direct file modification or source
  execution, and is not a hosted or multi-user security boundary.

## Existing defects and technical debt

Immediate risks are per-file persistence, sequential cross-file updates, missing
file locking, no backup encryption, no backup integrity/retention policy, and
no comprehensive append-only business/security audit trail.

The broad exception guard in UI operations remains a last-resort user-safe
boundary and is logged. It should not be used to hide new programming defects.
No functional rewrite was made in Milestone 0.

## Dependency and environment findings

Runtime dependencies are provided by the Python standard library. Optional
development dependencies are pinned in `pyproject.toml`: mypy 1.15.0 and Ruff
0.11.13. `pyproject.toml` declares Python 3.10 as the minimum. Tkinter is a
system dependency and cannot be supplied by the Python virtual environment.

## Documentation and synthetic data

The existing audience-specific documentation is retained. Test and report
files under `test_files/` are synthetic demonstration data and must not be
presented as real school records. The repository ignores current and backup
record files, logs and diagnostic directories.

## GitHub Actions verification

The workflow is `.github/workflows/ci.yml`. It triggers on both pushes and pull
requests, runs on `windows-latest`, and declares Python 3.10 and 3.13 matrix
jobs that execute Ruff lint, Ruff formatting, mypy and unittest discovery.

The run published at
`https://github.com/SamuelNiiOdoiOddoye/-TSMS-Telix_School_Management_System_New/actions/runs/46175946881`
for final head `fc46d4968441b6d1b4e790786f5d428e511f069a` concluded failure.
Both matrix jobs concluded failure at a matrix/job level, but GitHub exposed
no executed steps, runner details or accessible job logs. Therefore:

- Python 3.10: remote result is unavailable/failing at job level; no gate result
  can be claimed.
- Python 3.13: remote result is unavailable/failing at job level; no gate result
  can be claimed.
- A local Python 3.13.5 run is documented separately and is not evidence of the
  3.10 remote job.

## Acceptance status

Milestone 0 quality stabilization, audit documentation and legacy compatibility
documentation are applicable work. The future Django/DRF, PostgreSQL/RLS,
React/TypeScript, school-local server, device authorization, synchronization,
and audit subsystem remain intentionally unimplemented.
