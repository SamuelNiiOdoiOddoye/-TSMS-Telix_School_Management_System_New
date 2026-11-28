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
  entry module at `main.py`, 145 automated tests, and one GitHub Actions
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

- 145 unittest tests passed.
- Ruff lint passed.
- Ruff formatting found five files requiring formatting.
- mypy found five errors in `logging_config.py`, `window.py` and `app.py`.

The mypy findings were corrected by using dynamic Tk attributes through
`getattr`/`setattr` and by guarding nullable thread and Tkinter callback
exception values. All three quality gates now pass:

- `ruff check .`: passed.
- `ruff format --check .`: passed.
- `mypy telix`: passed.
- `python -m unittest discover -s tests -t .`: 145 tests passed.

The result was measured locally on Python 3.13.5. It does not itself establish
the complete Python 3.10 CI result; 3.10 remains in the CI matrix.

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

## Acceptance status

Milestone 0 quality stabilization, audit documentation and legacy compatibility
documentation are applicable work. The future Django/DRF, PostgreSQL/RLS,
React/TypeScript, school-local server, device authorization, synchronization,
and audit subsystem remain intentionally unimplemented.
