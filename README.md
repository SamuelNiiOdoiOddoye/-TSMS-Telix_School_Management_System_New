# Telix School Management System

Telix is a local desktop school-management application built with Python and Tkinter. Local V1 accounts use fixed roles to manage or review student, teacher, academic, attendance, and finance records, with linked reports and CSV export.

> **Project status:** The established V1 application remains a local desktop app backed by JSON files. A separate Milestone 1 Django/React web foundation now exists, but it does not yet implement school-record workflows or replace V1. Review [Milestone 1 architecture and foundation](documentations/milestone-1-foundation.md), [Known limitations](#known-limitations), and [Data files and privacy](#data-files-and-privacy) before using real student information.

## Contents

- [Current features](#current-features)
- [Run the application](#run-the-application)
- [How the application works](#how-the-application-works)
- [Requirements and installation](#requirements-and-installation)
- [Milestone 1 web foundation](#milestone-1-web-foundation)
- [Session diagnostics and bug reporting](#session-diagnostics-and-bug-reporting)
- [Run the application](#run-the-application)
- [Run the tests](#run-the-tests)
- [Manual desktop acceptance checklist](#manual-desktop-acceptance-checklist)
- [Data files and privacy](#data-files-and-privacy)
- [Architecture](#architecture)
- [Project structure](#project-structure)
- [Changes in the modular restructure](#changes-in-the-modular-restructure)
- [Development phases](#development-phases)
- [V2 — Telix platform](#v2--telix-platform)
- [Known limitations](#known-limitations)
- [Contributing](#contributing)
- [License and usage](#license-and-usage)

![TSMS Landing Screen](documentations/Screenshots/log_in_screen.png)

## Current features

### V1 local accounts and roles

- Requires a local account login before opening the workspace. Role is loaded
  from the account record; the login screen has no role selector. Logout clears
  the in-memory session and returns to login.
- Supports `SUPER_ADMIN`, `ADMIN`, `TEACHER`, `FINANCE_OFFICER`, and `STUDENT`.
  Navigation is role-aware and service methods independently enforce
  permissions; hiding a tab is not the security boundary.
- Student accounts require a persisted link to one student ID. Student service
  reads, academic history, assessment scores, attendance, and report exports
  are scoped to that link, and cannot be widened by supplying another ID.
- Teacher, finance, and student views return only fields needed for their
  role. Finance access includes student fee/payment information and salary
  summaries, not teacher personal records.
- Account emails are compared case-insensitively and invalid login feedback
  does not distinguish missing, disabled, or incorrect credentials.
- Stores salted `scrypt` password hashes only. Passwords are excluded from
  authenticated-user objects, reports, and application log messages.
- The one-time Super Admin bootstrap refuses to replace an existing
  Super Admin. Super Admins and Admins can manage accounts in the User
  Management tab, subject to role-assignment and account-protection rules.
- Super Admins can assign any V1 role. Admins can create and manage Teacher,
  Finance Officer, and Student accounts only; they cannot view or modify
  Super Admin/Admin accounts or create/promote a Super Admin.
- Account management supports creation, contact/role updates, and activation
  or deactivation. Student accounts must stay linked to an existing student.
  The last active Super Admin cannot be deactivated or demoted, and a signed-in
  administrator cannot deactivate or change their own role.
- The selected account's read-only access profile is derived from the existing
  V1 role capability set; it does not provide per-user permission editing.
- Optional local demo self-registration is controlled by the explicit
  `TELIX_ENABLE_DEMO_REGISTRATION=1` environment flag. It never asks for a role
  and creates a Teacher account only; account creation is rejected by the
  service when the flag is off.

| V1 role           | Current access                                                                                                                          |
| ----------------- | --------------------------------------------------------------------------------------------------------------------------------------- |
| `SUPER_ADMIN`     | All V1 workflows and records; full V1 account management                                                                                |
| `ADMIN`           | School operations, academics, attendance, reports, finance, and limited account management                                              |
| `TEACHER`         | Limited student identity/class details, academics, assessments, attendance, and teaching reports; no finance or teacher personnel files |
| `FINANCE_OFFICER` | Fee/payment records, expenses, fee-relevant student fields, salary totals, and finance reports; no academic or teacher personal records |
| `STUDENT`         | Own linked student profile fields, academic history, assessments, attendance, and own reports only                                      |

V1 role enforcement is local application authorization, not hosted identity,
multi-user coordination, audit logging, or protection from someone with direct
access to the computer and its JSON files.

### Intended school account model — target, not yet implemented

The future school platform will use two primary **application access categories**: **School Administrator** and **School Staff**. Each account will also display the person's **official position in the school** as a separate field. For example, an account can have the application access category **School Administrator** while the person's official position is **Head of Academics**. A staff account might display **Mathematics Teacher**, **School Nurse**, **Librarian**, or **Finance Officer**.

Account creation will ask the administrator to select the access category, then choose an official position from the relevant list. An **Other** option will reveal a text field for the school's own position title. Permissions will be assigned through configurable permission profiles and/or granular permissions; the position label is descriptive and must not automatically grant broad access. Specialist positions are positions within the two categories, not separate primary account categories.

Student records and student-related workflows remain core school data. Student is not part of the intended school staff account model, and student/parent-facing accounts are deferred for separate future consideration. The current code still contains a STUDENT role; its removal from code and account-creation options is a separate future implementation task and is deliberately not part of this documentation-only change.

![TSMS filled credentials screen](documentations/Screenshots/filled_credentials.png)

### Dashboard

![TSMS dashboard screen](documentations/Screenshots/dashboard_screenshot.png)

- Displays total and active student counts, teacher count, and attendance percentage.
- Shows expected fees, receipts, outstanding balance, salaries, other expenses,
  total expenses, and collected-cash profit or loss.
- Provides quick navigation to student, teacher, academics, assessment,
  attendance, and finance workflows.
- Refreshes the application views after successful record changes.

### Student records

![TSMS student tab](documentations/Screenshots/students_tab.png)

- Create, view, search, update, and delete student records.
- Stores Student ID, name, date of birth, class, fees, gender, address, phone, email, medical information, and parent or guardian contact details.
- Generates an ID when the ID field is left blank; manually supplied IDs are accepted.
- Searches by Student ID and filters the table by class.
- Tracks Active, Inactive, or Withdrawn status and supports filtering by status.
- Allows Active/Inactive changes and withdrawal; a withdrawn student can only
  remain withdrawn or be explicitly reactivated.
- Prevents duplicate IDs without regard to case and does not allow an existing Student ID to be changed during an update.
- Requires a selected record before updating. Deletion requires confirmation.

### Teacher records

![TSMS teacher tab](documentations/Screenshots/teachers_tab.png)

- Create, view, search, update, and delete teacher records.
- Stores Teacher ID, name, date of birth, class or subject, salary, gender, address, phone, email, medical information, and emergency contact.
- Generates an ID when the ID field is left blank; manually supplied IDs are accepted.
- Searches by Teacher ID.
- Prevents duplicate IDs without regard to case and does not allow an existing Teacher ID to be changed during an update.
- Requires a selected record before updating. Deletion requires confirmation.

### Academic records

![TSMS academic records tab](documentations/Screenshots/academic_records_tab.png)

- Create, view, update, and delete a student's score records.
- Associates each score with an existing student by Student ID.
- Stores subject, whole-number score from 0 to 100, term, and academic year.
- Searches for a student by ID and displays that student's linked academic records.
- Shows score counts and average scores grouped by saved academic-year and
  term labels, preserving period names when a catalog is later renamed.
- Prevents duplicate subject entries for the same student, term, and academic year.
- Removes a student's linked academic records when that student is deleted.

### Academic setup and enrollment

![TSMS academic setup and enrollment](documentations/Screenshots/academic_setup_classes_tab.png)

- Create, view, update, and delete classes, subjects, academic years, and terms
  from the **Academic Setup** tab.
- Create and maintain student enrollments linked by explicit student, class,
  and academic-year IDs.
- Assign teachers to managed subjects by academic year. Assignments prevent
  deletion of referenced teachers, subjects, or academic years.
- Keep enrollment history through effective start/end dates; transfers within
  an academic year must not overlap.
- Validate term/enrollment dates against the selected academic year and prevent
  deleting classes or years that are still referenced.

New academic records select a managed subject, term, and academic year and
persist their stable catalog IDs with display names. Existing legacy records
without those IDs remain readable and can still be edited using their saved
text values.

### Assessments and grading

![TSMS assemssments and grading tab](documentations/Screenshots/assessments_tab.png)

- Configure weighted or unweighted grading per academic year, with an optional
  term-specific override.
- Define assessment components and weights (for example, Coursework 40% and
  Exam 60%) and school grading bands.
- Record and maintain per-student, per-subject component scores from 0 to 100.
- Calculate a subject grade once all configured components have scores;
  weighted mode applies configured weights, while unweighted mode averages
  components equally.
- View assessment component scores in Reports and export the visible rows to CSV.

Profiles and component scores are stored separately from legacy academic
records; the existing one-score-per-subject/term/year records remain supported.

### Attendance

![TSMS attendance tab](documentations/Screenshots/attendance_tab.png)

- Record Present, Absent, Late, or Excused attendance for a student on a date.
- Attendance is linked to the student's enrollment effective on that date;
  dates outside the academic year or enrollment are rejected.
- Prevents duplicate records for the same student and date.
- View attendance history with date, student, and class filters; select records
  to update or delete them.
- Displays status counts and an attendance percentage. Present and Late count
  as attended; Excused records are excluded from the percentage denominator.
- Student deletion also removes linked attendance records.

Attendance, explicit transfer/promotion, withdrawal, re-enrollment, and student
status are available as separate workflows. Status is Active, Inactive, or
Withdrawn; enrollment history remains effective-dated. A consolidated
student-status and enrollment lifecycle timeline/report is not yet available.

### Reports

![TSMS reports tab](documentations/Screenshots/reports_tab_student_details_tab.png)

- Shows student and parent or guardian contact details.
- Shows teacher contact and emergency-contact details.
- Shows academic records alongside the student's name and explicitly labels
  the class as current, rather than implying it was the historical class.
- The Academic Records workspace shows per-period subject counts and average
  scores for the searched student.
- Shows attendance history with counts and attendance percentage.
- Shows payment and expense entries with a financial summary.
- Filters students by ID, status, and class; teachers by ID/name; academic and
  assessment records by student filters and subject/term/year search; attendance
  by student filters, class, status, and date range; and finance by student ID,
  category, and date range.
- Exports visible report table data to CSV.
- Displays a clear empty-state row when a report has no matching records.

### Finance

![TSMS finance tab](documentations/Screenshots/finance_students_payment_tab.png)

- Records student payments, including partial payments, dates, amounts, and
  optional descriptions.
- Calculates expected fees from student records, received payments, remaining
  balances, and overpayments retained as student credit.
- Records, updates, and deletes categorized school expenses.
- Includes teacher salaries and other expenses in the financial summary;
  profit/loss is calculated from received income minus those expenses.
- Uses `Decimal` values and displays totals in Ghana cedis (GHS).

This is a basic cash summary, not an invoicing or accounting system. Fees are
still one expected amount per student; there are no fee schedules, invoices,
academic-period allocations, payment receipts, or audit trail.

### Validation and data handling

- Checks required fields, date format and supported age ranges, phone numbers, email format, non-negative amounts, and score range.
- Parses, rounds, persists, and totals money using `Decimal` at two decimal places; JSON stores exact decimal values as strings to avoid binary floating-point drift.
- Normalizes IDs and supports legacy field names when reading older student, teacher, and academic JSON records.
- Creates a JSON backup before saving over an existing data file.
- Writes through a temporary file and replaces the target file after a successful write.
- Reports malformed JSON and file access errors to the user instead of silently treating the file as empty.
- Emits operational log messages to stderr and to the configured local log file. Exception logging can include exception messages and tracebacks; review and sanitize logs before sharing.
- Includes automated tests for core helpers, validation, storage, record services, financial calculations, and workflows.

## Session diagnostics and bug reporting

**Status: Implemented for local desktop diagnostics.** The application configures operational logging and installs exception hooks for unhandled Python exceptions, thread exceptions, and Tkinter callback exceptions. When a report can be written, it is saved locally under the configured application-data `issue_log/` directory. The UI displays the saved path for supported exception-report flows.

### What is captured

- Timestamp, application version, Python version, platform, and the source of the exception.
- A traceback for the captured exception.
- Operational log events written by the application.

The current implementation does not provide a dedicated user-authored **Report a Bug** form, automatic upload, automatic email, or guaranteed capture of every failure. Power loss, forced process termination, or an unwritable diagnostic directory can prevent report creation. Log rotation and retention policy also require further work.

### Privacy and safe sharing

Diagnostic reports can contain exception text and local file paths. Review a report before sharing it. Remove or redact credentials, secrets, personal information, school details, and any unnecessary paths. Never attach school-record JSON files, backups, or passwords to a support request.

If a report cannot be created, provide the operating system and Python version, the steps that reproduce the issue, expected and actual behaviour, and a sanitized traceback. Keep generated logs and reports out of Git.

## How the application works

### Typical workflow

1. Bootstrap the first Super Admin if needed, launch the app, and sign in. The
   dashboard then loads saved records and calculates its current summary.
2. In **Students** or **Teachers**, complete the form and choose **Add Student** or **Add Teacher**. IDs are generated when blank; otherwise enter a unique ID.
3. To edit a record, select its row in the table, change the form values, and choose **Update Selected**. The original ID is kept unchanged.
4. Use the exact-ID search controls to find a student or teacher. The Students
   tab supports class and lifecycle-status filters.
5. In **Academic Setup**, create the classes, academic years, subjects, and terms your school uses. Add a student enrollment by selecting its student, class, and year and setting its effective start date.
6. In **Academic Setup → Teacher Assignments**, assign a teacher to a
   managed subject for an academic year.
7. In **Academic Records**, search for and confirm a student, select a managed subject, term, and academic year, enter a score, then choose **Add Score**. Existing entries can be selected and updated or deleted; searching a student shows saved per-period score averages.
8. In **Assessments**, configure grading components and bands for an academic year or term, enter component scores, and calculate the grade once all components are recorded.
9. In **Academic Setup → Enrollments**, use **Transfer / Promote** to close the current enrollment and create its successor, or record a withdrawal effective on the selected date.
10. In **Attendance**, choose an enrolled student, date, and status to record attendance. Filter history by date, student, or class; select a record to update or delete it.
11. In **Students**, set a student's status to Active, Inactive, or Withdrawn.
    Use the status filter and confirm reports show the selected population.
12. Open **Reports** to view linked student, teacher, academic, assessment,
    attendance, and finance data. Use the report filters for student, teacher,
    academic text, attendance status and dates, and finance category and dates.
13. In **Finance**, record payments and school expenses, then review expected
    income, received income, outstanding balances, student credit, expenses,
    and profit/loss.

Successful changes trigger refreshes of the relevant tables and summary views. Delete actions ask for confirmation. Deleting a student also removes linked academic records, assessment component scores, enrollments, and attendance records; payment history blocks deletion. These JSON file updates are sequential and are not a cross-file transaction.

### Validation rules

- Required form fields must be completed.
- Dates of birth use `YYYY-MM-DD`. Students must be between 0 and 100 years old; teachers must be between 18 and 100 years old.
- Phone numbers must contain 10 to 15 digits, optionally prefixed with `+`. Spaces and hyphens are removed when validating.
- Email addresses must follow a basic `local@domain.suffix` format.
- Fees and salaries must be numeric, finite, and non-negative.
- Academic scores must be whole numbers from 0 through 100.
- Student, teacher, and academic identifiers are compared without regard to case for lookup and duplicate checks.

## Requirements and installation

For dedicated setup instructions for Windows, Linux, and macOS, see the [Installation guide](documentations/InstallationREADME.md). The [documentation library](documentations/README.md) also separates the current implementation, target system blueprint, and role-specific guides.

- Python 3.10 or later.
- Tkinter/ttk, normally included with standard Windows and many desktop Python distributions.
- No third-party Python packages are required for the V1 desktop app and its
  legacy standard-library test suite.
- The parallel Django web backend uses the optional `.[web]` extra; its API tests
  run separately from the legacy standard-library test suite.
- The React/TypeScript web client requires Node.js 22.12+ or 24+ and npm.
- The contributor baseline is Python 3.13, recorded in `.python-version`; CI tests Python 3.10 and 3.13.

Clone or download the repository, then open a terminal in the repository root. No installation is required for the application itself. To install the pinned development tools for linting, formatting, and type checking:

```powershell
python -m pip install -e ".[dev]"
```

### Milestone 1 web foundation

The existing desktop runtime is preserved. The new Django/DRF + PostgreSQL RLS
backend and React/TypeScript/Tailwind client are separate and do not yet expose
student, teacher, academic, attendance, finance, or legacy JSON-import workflows.
See the [Milestone 1 architecture and foundation guide](documentations/milestone-1-foundation.md)
for API routes, school-scoped authentication, RLS policy behavior, Docker Compose
setup, test commands, and known release gaps.

The web foundation's frontend tests and build are run from `frontend/`:

```powershell
Set-Location frontend
npm ci
npm test
npm run build
```

Browser flows use Playwright and a disposable SQLite database only to validate
the web/API session journey; they do not prove PostgreSQL row-level security.
The dedicated PostgreSQL job uses migrations as `telix_migrator` and runtime
RLS assertions as `telix_app`. Locally, live PostgreSQL 18 verification passed
three runtime-role tests and `verify_rls`; Docker startup remains unexecuted
until Docker is available.

## Run the application

Create the initial local administrator once:

```powershell
python -m telix.bootstrap_admin
```

The command prompts for the administrator name, email, and phone, then prompts
twice for a password without echoing it. Enter the Telix Super Admin details
provided by the account owner. Passwords must be at least 12 characters. The
password is never shown or stored in plaintext. Do not pass it as a
command-line argument. Alternatively, set `TELIX_SUPERADMIN_NAME`,
`TELIX_SUPERADMIN_EMAIL`, `TELIX_SUPERADMIN_PHONE`, and
`TELIX_SUPERADMIN_PASSWORD` in the environment for a controlled automated
bootstrap; unset the password variable afterward. If an account already
exists, bootstrap makes no changes.

Then launch:

From the project root:

```powershell
python .\main.py
```

Alternatively:

```powershell
python -m telix
```

### Development-only demo accounts

To show **Create Local Demo Account** on the login screen in a PowerShell
development session, explicitly enable the opt-in before launching Telix:

```powershell
$env:TELIX_ENABLE_DEMO_REGISTRATION = "1"
python .\main.py
```

Self-registration collects full name, email, and a password with confirmation.
It uses the existing password policy and creates only a Teacher account; it
cannot assign Admin or Super Admin. The feature is disabled unless the flag is
set to `1`. Keep it disabled for production installations and unset the
environment variable when the demo session ends.

For a disposable development copy only, run:

```powershell
python -m telix.bootstrap_demo_accounts
```

The repeatable bootstrap creates these reserved `.invalid` accounts when they
are missing: `demo-super-admin@telix.example.invalid`,
`demo-admin@telix.example.invalid`, `demo-teacher@telix.example.invalid`,
`demo-finance@telix.example.invalid`, and
`demo-student@telix.example.invalid`. It creates the synthetic
`DEMO-STU-001` record only if that ID is absent and links the student account
to it. It never resets an existing account or password. Each missing account's
password and confirmation are entered interactively with hidden input; no
password is echoed. Do not run this bootstrap against production data.

The portfolio-only path creates one synthetic Teacher account without
prompting:

```powershell
python -m telix.bootstrap_demo_accounts --portfolio-only
```

**Development-only portfolio credentials**

- Email: `demo-teacher@telix.example.invalid`
- Password: `TelixDemo!2026`
- Role: Teacher

This account is synthetic, has no student link, and must never be used with
production records or on a production installation. The bootstrap creates it
only when that email is absent; it will not reset an existing account's
password. Use a disposable checkout/data directory.

On systems where the `python` launcher points to the wrong interpreter, use the full path to the desired Python executable in place of `python`.

The app requires a graphical desktop session. The current test suite does not
need to open a Tkinter window.

## Run the tests

Run the complete standard-library test suite from the project root:

```powershell
python -m unittest discover -s tests -t .
```

Tests use temporary data files so they do not intentionally read or overwrite the application's local school records.

Run the new backend API tests independently (SQLite is not RLS evidence):

```powershell
Set-Location backend
$env:DJANGO_DEBUG = "1"
$env:DJANGO_SECRET_KEY = "test-only"
python manage.py test tests
```

The RLS-specific integration cases run only on a real PostgreSQL database;
see the [Milestone 1 guide](documentations/milestone-1-foundation.md) for the
required non-bypass test role and CI job.

Run the configured code-quality checks with:

```powershell
ruff check .
ruff format --check .
mypy telix
```

These checks also run in GitHub Actions for pull requests and pushes.

### Manual desktop acceptance checklist

Automated Tk smoke tests cover startup, tab registration, login success/failure,
logout, and report rendering. Use the
[manual desktop acceptance checklist](tests/manual_acceptance.md) in a
disposable copy of the repository for full acceptance; do not use live school
records.

## Data files and privacy

The application reads and writes these files in the project root:

| File                       | Contents                                                                   |
| -------------------------- | -------------------------------------------------------------------------- |
| `student_records.json`     | Student and parent/guardian records                                        |
| `teacher_records.json`     | Teacher records                                                            |
| `academic_records.json`    | Student academic records, with managed catalog IDs on newly linked records |
| `classes.json`             | Managed class catalog                                                      |
| `subjects.json`            | Managed subject catalog                                                    |
| `academic_years.json`      | Academic-year definitions                                                  |
| `terms.json`               | Terms linked to academic years                                             |
| `enrollments.json`         | Effective-dated student class enrollments                                  |
| `teacher_assignments.json` | Teacher, subject, and academic-year assignments                            |
| `attendance_records.json`  | Student attendance linked to the effective enrollment                      |
| `assessment_records.json`  | Per-student assessment component scores                                    |
| `grading_profiles.json`    | Grading components, weights, and grade bands                               |
| `payments.json`            | Student payments and payment descriptions                                  |
| `expenses.json`            | Categorized school expense entries                                         |
| `users.json`               | Local account data; contains salted password hashes                        |

If a file does not exist yet, it is treated as an empty record list. Before overwriting an existing file, the application copies it to the corresponding `*.backup.json` file. Saves are written to a temporary file in the same directory and then replace the main file. A backup is a recovery aid, not a substitute for regular off-device backups.

Money is held and calculated as `Decimal` in application code. New fee and salary values are serialized as strings in JSON (for example, `"1250.50"`), preserving exact cents. Existing JSON numbers and legacy field names remain readable. A subsequent successful save writes normalized records. Invalid JSON is reported as a storage error; the app does not automatically restore a backup.

These files may contain sensitive personal information about children, families, and staff. Keep them out of public repositories and untrusted backups. The `.gitignore` excludes the record files, legacy data directory, backups, logs, Python bytecode, local environments, and the bundled `ai changes/` directory from future untracked additions. The `ai changes/` directory is personal local material: it is intentionally not part of the project source. **Ignoring a path does not untrack files already committed or staged by Git.** Check tracked files and repository history before publishing; removing a sensitive file from the latest commit does not remove it from earlier commits.

The application has no encryption at rest, audit history, or account recovery.
Role policy is a fixed V1 capability map rather than configurable permission
management. Keep the repository and local data files private and use
operating-system account security. The account file and its backups are ignored
by Git.

## Architecture

The code is separated by responsibility:

1. **`telix/core/`** — shared validation, text normalization, identifiers, search, amount conversion, formatting, and application errors.
2. **`telix/storage/`** — JSON file persistence and a generic repository that normalizes loaded records.
3. **`telix/students/`, `telix/teachers/`, `telix/academics/`** — field definitions, legacy normalization, validation, repositories, and record-specific business rules. Academic setup and enrollment rules are implemented in `academics/structure_service.py`.
4. **`telix/attendance/`** — attendance validation, JSON repository, and service summaries linked to effective-dated enrollment.
5. **`telix/finance/`** — expected fee, payment, balance, credit, salary, expense, and profit/loss calculations with ledger repositories and services.
6. **`telix/services/`** — service construction and workflows spanning record types, including student deletion with linked academic and attendance records.
7. **`telix/authentication/`** — local account persistence, salted password
   hashing, login verification, and in-memory session state.
8. **`telix/ui/`** — the login screen, Tkinter app shell, shared tab context,
   reusable forms and tables, feedback, and one tab module per screen.

The UI calls services; services apply business rules through repositories; repositories use the JSON storage layer. This keeps validation and record rules out of screen event handlers. `telix/ui/app.py` composes the services and registers the tabs. `main.py` and `telix/__main__.py` provide the two launch commands.

The parallel Milestone 1 web foundation is organized separately: `backend/`
contains the Django/DRF API and tenant security boundary, `frontend/` contains
the React/TypeScript/Tailwind client, and Docker Compose wires the PostgreSQL
database, migrations, backend, and reverse proxy. It does not replace or import
the V1 JSON repositories.

## Project structure

```text
Telix_School_Management_System_new/
├── main.py
├── backend/
│   ├── config/
│   ├── tenancy/
│   ├── accounts/
│   └── tests/
├── frontend/
│   ├── src/
│   └── e2e/
├── infrastructure/
│   └── postgres/
├── docker-compose.yml
├── telix/
│   ├── __main__.py
│   ├── bootstrap_admin.py
│   ├── config.py
│   ├── authentication/
│   ├── core/
│   ├── storage/
│   ├── students/
│   ├── teachers/
│   ├── academics/
│   ├── finance/
│   ├── services/
│   └── ui/
│       ├── app.py
│       ├── feedback.py
│       ├── operations.py
│       ├── theme.py
│       ├── window.py
│       ├── tabs/
│       └── widgets/
├── tests/
├── documentations/
│   └── milestone-1-foundation.md
├── assets/
├── .github/
│   └── workflows/
│       └── ci.yml
├── .python-version
├── pyproject.toml
├── CHANGELOG.md
├── .gitignore
└── README.md
```

`assets/` contains application assets such as window icons. `Telix School Management System V1.md` and `Telix School Management System V2.md` preserve the project's Markdown specifications. Personal change bundles and live record files are local-only and ignored.

## Changes in the modular restructure

The modular restructure recorded in [CHANGELOG.md](CHANGELOG.md) reorganized the original flat `ui/` code into the `telix` package and moved the launch point to the project root. Its notable changes include:

- Split the single application shell into a small app composition root and separate dashboard, students, teachers, academics, reports, and finance tabs.
- Separated record schemas, normalization, validation, repositories, and business services for students, teachers, and academics.
- Consolidated JSON persistence and normalization in reusable storage components.
- Extracted shared helpers for identifiers, validation, searching, text handling, formatting, and amounts.
- Moved linked student/academic deletion into a dedicated workflow service.
- Added `unittest` coverage for core helpers, JSON storage, normalization, record services, finance calculations, and cross-record workflows.
- Removed the obsolete flat `ui/` implementation and its superseded service test, which imported old modules; the active application and tests now use `telix/`.
- Changed fees, salaries, and summary calculations to `Decimal`, serializing decimal amounts exactly as JSON strings.
- Added privacy-conscious operational logging, pinned development tooling, Ruff and mypy configuration, and a GitHub Actions quality/test workflow.
- Added ignore rules for the personal `ai changes/` bundle, generated archive, legacy data directory, backups, and logs.

The restructure is intended to preserve the existing screens, record locations, validation behavior, and application workflows while making the code easier to maintain. Existing numeric JSON amounts remain readable; newly written monetary amounts are represented as decimal strings.

## Development phases

Telix is being developed in stages. The current product is **V1: a local, single-machine desktop application
with one active account session at a time**. It supports fixed local V1 roles
and does not coordinate concurrent users. V1.x progressively completes and
hardens that application; it is not an enterprise SaaS product. **V2 is a separate
planned evolution** into the larger multi-user, multi-tenant Telix platform.
Roadmap items below are planned unless explicitly identified as implemented.

### V1 — Local desktop school-management foundation

**Purpose:** Build a reliable, modular school-management application for
fundamental school records and workflows on one local desktop.

#### V1.0 — Core foundation

**Status: Substantially complete.** V1.0 established the current architectural
foundation:

- Python desktop application using Tkinter/ttk.
- Modular student, teacher, and academic-record domains.
- JSON persistence behind repository/service boundaries.
- Student and teacher record CRUD, search, field validation, and legacy-data
  normalization.
- Academic score records associated with students, with term/year fields and
  duplicate checks.
- Finance summary foundations using `Decimal` rather than binary floating
  point.
- Shared error handling, reusable form/table widgets, and operational logging
  that avoids record values.
- Automated unit and workflow tests, Ruff linting and formatting, mypy, and
  GitHub Actions CI.
- Ignore rules for local school records, backups, and personal change files.

“Substantially complete” describes the foundation, not completion of the full
V1 acceptance criteria below.

#### V1.1 — Core records completion

**Status: In progress.** Student and teacher create/view/search/update/delete
workflows and basic academic-record CRUD are present. The Academic Setup tab
now manages class, subject, academic-year, and term catalogs plus
effective-dated enrollments. Service tests cover core constraints and
enrollment history. Automated UI checks cover startup and report rendering,
but full GUI acceptance remains outstanding.
Remaining:

- Complete validation, meaningful errors, persistence, UI integration, and
  tests across all core records and their relationships.

#### V1.2 — Academic management

**Status: In progress.** Managed classes, subjects, academic years, terms, and
effective-dated enrollment are present in Academic Setup. New academic records
can be linked to managed subjects, terms, and academic years, while legacy
records retain their text-based compatibility. Configurable assessment
components, year/term grading profiles, weighted or unweighted grade
calculations, and assessment reporting are implemented. Teacher/subject
assignments and per-period academic summaries are implemented. Broader
academic history/reporting and phase-wide acceptance remain outstanding.

This phase remains local desktop V1 work. It does not add V2 multi-tenancy,
APIs, or mobile apps.

#### V1.3 — Attendance and student lifecycle

**Status: In progress.** Daily attendance is implemented for Present, Absent, Late,
and Excused statuses, linked to the effective enrollment and academic year. Subject-specific attendance is a V1 target requirement and is not implemented in the current build.
Explicit transfer/promotion and withdrawal actions preserve effective-dated
enrollment history, and re-enrollment can be added without overlap. Student
status (Active, Inactive, Withdrawn), status filtering, duplicate attendance
prevention, filters, summaries, and student-removal cleanup are implemented.
The consolidated lifecycle timeline and full phase acceptance remain
outstanding.

#### V1.4 — Finance

**Status: In progress.** Student payment and expense records support
create/update/delete and JSON persistence. Payment statement import/extraction is a V1 target requirement and is not implemented; current payments are entered manually. The finance summary reports expected
fees, receipts, outstanding balances, overpayment credit, salary expense,
other expenses, total expenses, and collected-cash profit/loss using `Decimal`.
Student deletion is blocked while payment history remains, avoiding an orphaned
financial record. Fee schedules, invoices, payment allocation by academic
period, bank/mobile-money statement extraction, audit history, and phase-wide acceptance remain outstanding. Statement extraction must be specified as a reviewable workflow; a safe proposed approach is to extract candidate transactions for finance-officer matching and approval before posting.

#### V1.5 — Reports and administration

**Status: In progress.** Reports include linked student/guardian, teacher,
academic, assessment, attendance, payment, and expense data; student, teacher,
academic, attendance, and finance filters; empty-state feedback; CSV export of
displayed rows; and dashboard financial statistics. Academic performance
summaries are available in Academic Records. Complete phase-wide GUI
acceptance remains outstanding.

#### V1.6 — UX/UI completion

**Status: In progress.** The current application has reusable widgets,
navigation, validation feedback, delete confirmations, and table empty states.
A V1 release still needs a systematic review of navigation, layout, typography,
spacing, error states, dialogs, icons, keyboard usability, accessibility
basics, and supported desktop window sizes. Continue to prefer shared UI
components over duplicated behavior.

#### V1.7 — Testing, reliability, and release hardening

**Status: In progress.** CI currently runs tests, Ruff lint and format checks,
and mypy on Python 3.10 and 3.13. Local automated tests cover authentication,
core helpers, JSON storage, normalization, record services, finance
calculations, selected workflows, and report/login UI smoke tests. Local
quality gates do not substitute for a confirmed GitHub Actions run; a
repository execution-quota or subscription restriction must be distinguished
from an application-code failure. The remaining work includes confirming
remote CI when available, additional lifecycle and failure-path acceptance,
full desktop acceptance, Python 3.10 execution, and clean-install verification.

A phase is complete only when its behavior, UI workflow, validation,
persistence, error handling, relevant tests, CI, lint, format, type checks,
and documentation meet its acceptance criteria.

#### V1.8 — Documentation and release

**Status: In progress.** This README documents the current product, its
limitations, authentication setup, and the staged V1-to-V2 boundary. Local V1
Local role-based login/logout, student record scoping, Super Admin bootstrap,
and development-only demo-account bootstrap are implemented. Before
declaring and tagging a V1 release, complete the full acceptance criteria,
verify manual desktop workflows and clean-install behavior, confirm passing
CI, and review documentation against the shipped behavior. No V1 release tag
is claimed by this roadmap.

### V1 completion criteria

V1 is not complete until the application reliably demonstrates secure local
V1 role-aware login/logout/bootstrap; core student and teacher records; managed
classes, subjects, years, terms and enrollment; academics and student history;
attendance and lifecycle workflows; per-student expected fees, payments,
outstanding/credit balances, expenses, and accurate cash summaries; useful
reports; coherent UI behavior;
automated unit, service, repository and workflow tests; practical GUI
acceptance coverage; passing CI/lint/format/type checks; and documentation
consistent with the implementation.

## Milestone 1 web foundation

The first web-platform foundation is implemented in parallel with V1. It
establishes school-scoped identity, session authentication, explicit
permission-profile checks, forced PostgreSQL row-level security, a React login
shell, and Docker Compose packaging. It is not a feature-complete V2 platform
and does not replace the desktop app. See
[Milestone 1 architecture and foundation](documentations/milestone-1-foundation.md).

## V2 — Telix platform

V2 is a separate planned architectural stage, not functionality in this
desktop application. It is intended to evolve Telix into a multi-user,
multi-tenant school-management platform. The current V1 domain rules and
storage abstraction are inputs to that design, not proof that its features
already exist.

### Planned platform architecture

Milestone 1 selects and implements the initial Python/Django, Django REST
Framework, PostgreSQL, React/TypeScript, Tailwind CSS, and Docker Compose
foundation. Redis and Celery remain conditional on demonstrated background-job
needs; Flutter remains a possible later mobile client. The web platform is a
parallel foundation, not a complete school workflow replacement. The current
Tkinter/JSON desktop application remains the supported V1 implementation while
later migrations add and validate the school workflows and data-import process.

### Planned identity and tenant capabilities

- Cross-organization identity, role-based access control, authentication
  management, and security administration beyond the single local V1 Super
  Admin.
- Role-based access control, permission scopes, organization membership, and
  audit logging, with authorization designed centrally rather than scattered
  across UI code.
- Organizations, schools, branches, tenant-isolated data, school-specific
  configuration, academic years, terms, and settings.
- Explicit, enforceable ownership boundaries for every tenant-owned record.
- A conceptual access chain of user → membership → role → permissions → scope.

### Planned applications and functional areas

The eventual platform may include a Telix Admin control plane, school web
application, teacher, student, and parent/guardian experiences, an API layer,
and mobile applications. Planned functional areas include administration,
staff, academics, attendance, assessments, grading, assignments, timetables,
finance, invoices, payments, reports, communications, notifications,
documents, analytics, search, and settings. These are V2 goals and must not
be represented as current V1 features.

## Known limitations

- The current application is local and single-machine. It supports fixed
  Super Admin, Admin, Teacher, Finance Officer, and linked Student V1 roles,
  with local account assignment but no configurable per-user permissions, tenant
  isolation, or coordinated multi-user access. The target account model instead
  separates School Administrator/School Staff access category from official
  school position and configurable permissions. Authentication does not encrypt
  local JSON data at rest or prevent access by a person who can read the account
  file or application source on the same computer.
- Local JSON persistence has no database constraints, inter-process locking,
  or transaction spanning multiple files. Student deletion updates linked
  record files sequentially and may be interrupted partway through; payment
  history blocks student deletion.
- Each list operation reads its full JSON file. Backups are made during saves,
  but there is no backup/restore management UI.
- Finance tracks student payments and categorized expenses, but fees are still
  a single expected amount per student. There are no invoices, payment
  allocations by academic period, refunds, or financial audit history.
- Attendance and enrollment transitions have basic workflows but do not yet
  provide a consolidated student lifecycle timeline. Assignment history is
  linked to academic years, but class-specific timetables and an audit trail
  for assignment changes are not implemented.
- The app provides no encryption at rest or audit history. Keep local record
  files private, excluded from Git, and protected by operating-system account
  security.
- Existing JSON records may be incomplete or nonstandard. Review and clean
  records before any future import; import tooling and conflict handling are
  not yet implemented.
- Automated installer/distribution packaging and real-desktop GUI acceptance
  tests are not yet in place.

## Contributing

Contributions are welcome. For substantial changes, open an issue to discuss the approach first. Keep changes focused, follow the existing package responsibilities, and add or update tests for behavior changes. Run the test suite before submitting a pull request:

```powershell
python -m unittest discover -s tests -t .
```

## License and usage

No open-source license file is currently included in this repository. Do not assume that the source or project assets may be redistributed or used commercially without permission. Contact the project owner through samuel.oddoye@icloud.com to discuss licensing or commercial use.

## Contact

For bug reports, feature suggestions, collaboration, or licensing questions, open an issue in the repository or contact the project owner through samuel.oddoye@icloud.com.


## Contributors and acknowledgements

- **Samuel Nii Odoi Oddoye** — Project owner and developer.
- **Rowena Serwaah Danquah** ([@DSRowena](https://github.com/DSRowena)) — Manual QA testing and feedback.

