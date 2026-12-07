# Current TSMS Implementation

## What this directory describes

This document records the software that is present in this repository. It is intentionally separate from the [System Blueprint](../system_blueprint/README.md), which describes the intended school-local platform and future infrastructure.

**Current implementation:** The checked-in application is a single-computer Python/Tkinter desktop application with JSON-file persistence. It does not currently provide a school server, networked multi-user access, school VPN, device authorization service, configurable offline authorization, or synchronization.

## Application layers

```text
Tkinter interface
      ↓
Application services and authorization
      ↓
Domain validation and business rules
      ↓
Repositories
      ↓
Local JSON files
```

- `main.py`, `telix/__main__.py`: application entry points.
- `telix/ui/`: login, application shell, tabs, widgets, feedback, and presentation.
- `telix/authentication/`: local accounts, password hashing, sessions, roles, and user management.
- `telix/students/`, `telix/teachers/`, `telix/academics/`, `telix/attendance/`, `telix/finance/`: domain and service logic, including the desktop subject-attendance and statement-review workflows.
- `telix/services/`: service composition and cross-domain workflows.
- `telix/storage/`: JSON persistence and per-file backup/replace behaviour.
- `telix/reports/`: CSV export.
- `tests/`: automated unit, service, workflow, and UI smoke tests.

## Implemented capabilities

- Local login, logout, fixed V1 roles, and service-layer authorization.
- Student and teacher records.
- Academic years, terms, classes, subjects, enrollments, and teacher assignments.
- Academic records, assessment components, grading profiles, and scores.
- Daily and subject/session attendance records with duplicate protection.
- Manual finance entries, payment balances/credits, expense tracking, and summaries, plus review-first bank/mobile-money statement candidate extraction.
- Staff leave entitlements and approval, benefits eligibility/contributions, and monthly payroll calculation with deductions and employer cost reporting.
- Dashboard, role-scoped reports, and CSV export.
- Input validation, local operational logging, and exception diagnostics.

See the repository [README](../../README.md) and [V1 scope](../../Telix%20School%20Management%20System%20V1.md) for detailed workflows.

## Authentication and roles

Current code roles are `SUPER_ADMIN`, `ADMIN`, `TEACHER`, `FINANCE_OFFICER`, and `STUDENT`. Role capabilities are defined in `telix/authentication/roles.py`. Navigation visibility is a user-interface convenience; protected service methods enforce authorization. Student accounts require a linked student ID and are scoped to their own records. This describes the code as it exists today, not the agreed target account model. The target model uses two primary application access categories—School Administrator and School Staff—with a separate official-position field and independently configured permissions. Student is excluded from the intended staff account model, but the code change to remove the current Student account role is explicitly deferred to a separate implementation task.

This is local application authorization. It does not protect data from an operating-system user who can read or alter the JSON files or application source.

## Storage and data protection

The current storage layer uses JSON files on the local filesystem. A save creates a pre-write backup when a target file already exists, writes a temporary file, flushes it, and replaces the target. This is a per-file safeguard. It does not provide cross-file transactions, inter-process locking, database constraints, or encryption at rest.

Protect the computer and data directory with operating-system access controls. Use synthetic data for testing. Do not commit data files or share them in support requests.

## Diagnostics

The application configures local operational logging to stderr and a local log file, and installs exception hooks for Python, threads, and Tkinter callbacks. Exception logging may include exception messages and tracebacks. When report creation succeeds, a diagnostic text file is saved locally in the configured `issue_log` directory and the user is shown its path. Logs and reports are not automatically uploaded or emailed. Review and sanitize both before sharing; they may contain exception text, paths, or other context that should remain private. Review and sanitize a report before sharing it because exception text can contain context that should not leave the school.

## Explicitly deferred code change

The intended account model excludes Student as an available school account category. Student records, enrollment, academic history, assessments, attendance, fees, payments, and reports remain essential domain data and are not being removed. The current STUDENT role, login path, account-management option, demo-account handling, and related tests remain present until a separately authorized code change is undertaken.

## Known limitations

- Single-computer desktop execution; no coordinated concurrent access from multiple devices.
- JSON files rather than a relational database.
- No encryption at rest in the application storage layer.
- No school tenancy boundary or network isolation implementation.
- No school VPN, central school server, device enrollment/revocation, offline authorization, or synchronization implementation.
- No complete hosted lifecycle audit timeline in the legacy desktop client, accounting package, or academic-period fee allocation.
- No production installer or deployment orchestration for the target school-local architecture.

## Quality and acceptance

Run tests from the repository root:

```bash
python -m unittest discover -s tests -t .
```

Ruff, formatting, mypy, and UI smoke tests are configured in the repository. Check the current CI run rather than relying on historical pass counts. The [manual desktop acceptance checklist](../../tests/manual_acceptance.md) remains a separate requirement.

## Related documentation

- [Installation](../InstallationREADME.md)
- [Milestone 0 audit report](milestone-0-audit.md)
- [Legacy data compatibility](legacy-data-compatibility.md)
- [School and staff user guide](../guides/school-user-guide.md)
- [School IT administrator guide](../guides/school-it-administrator-guide.md)
- [Telix operations guide](../guides/telix-operations-guide.md)
- [Target architecture](../system_blueprint/README.md)
- [Architecture assessment artifacts](../../.github/modernize/rearchitecture/artifacts/architecture_index.md)
