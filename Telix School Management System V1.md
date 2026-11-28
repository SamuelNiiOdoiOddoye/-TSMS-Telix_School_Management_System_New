# Telix School Management System — V1

## Document purpose and status

This document describes the **current repository implementation** of TSMS V1. It must not be confused with the broader approved target architecture for school-local deployment. The code in this repository is a single-computer Python/Tkinter desktop application using local JSON files; it is not a networked school server, hosted platform, or coordinated multi-device deployment.

## Implemented application

The application is structured as:

```text
Tkinter UI → application services → domain rules → repositories → JSON files
```

Implemented workflows include:

- Student and teacher records, validation, search, update, and deletion safeguards.
- Managed classes, subjects, academic years, terms, effective-dated enrollment, and teacher-subject assignments.
- Academic records and configurable assessment components and grading.
- Daily attendance with enrollment/date validation, filters, and summaries.
- Active, inactive, and withdrawn student states, plus transfer/promotion workflows.
- Student payments, school expenses, balances/credits, finance summaries, and CSV reports.
- Role-aware dashboards, reports, and CSV export.
- Local authentication, logout, account management, salted scrypt password hashes, and service-layer authorization.
- JSON persistence with pre-write backups, temporary-file replacement, and explicit malformed-file handling.
- Local operational logging and exception diagnostics.

## V1 requirements not yet implemented

The following requirements remain in the intended V1 scope but are not present in the current desktop code:

- **Subject-specific attendance** in addition to the existing general/daily attendance workflow. The subject/session relationship, attendance uniqueness rule, teacher permissions, and reporting behaviour require detailed specification.
- **Payment statement extraction** for bank or mobile-money statements. The recommended safe workflow is extraction into candidate transactions followed by finance-officer review, matching, correction, and approval before posting to student balances. Supported formats, reconciliation rules, duplicate detection, and audit details remain to be specified.

The current build therefore supports daily attendance and manual payment entry only. These gaps must remain visible in V1 acceptance criteria and must not be described as implemented.

## Current V1 roles

The code defines five fixed roles:

| Role | Current scope |
|---|---|
| `SUPER_ADMIN` | Full access to the local V1 application and user administration |
| `ADMIN` | School operations and limited user administration; cannot manage Super Admin/Admin accounts |
| `TEACHER` | Teaching-related student, academic, assessment, attendance, and report workflows |
| `FINANCE_OFFICER` | Finance workflows, finance reports, fee-relevant student fields, and salary summaries |
| `STUDENT` | Own linked student information, academic history, assessments, attendance, and own reports |

Authorization is enforced by application services as well as role-aware navigation. A Student account must be linked to an existing student record, and its service access is scoped to that student. These are local application controls, not a security boundary against a person who can directly read or alter the computer's files or source code.

## Account management

- The first Super Admin is created with `python -m telix.bootstrap_admin`.
- Super Admins can manage supported V1 roles.
- Admins can manage Teacher, Finance Officer, and Student accounts only.
- Student accounts require a valid linked student ID.
- The final active Super Admin is protected from deactivation or demotion.
- Passwords are stored as salted scrypt hashes, not plaintext.
- Optional local demo self-registration is enabled only when `TELIX_ENABLE_DEMO_REGISTRATION=1`; it creates Teacher accounts and is a development/portfolio feature, not a production onboarding workflow.
- Demo bootstrap commands and portfolio credentials must only be used with disposable data.

## Data, privacy, and operational limits

- Records are stored in local JSON files. The current implementation does not encrypt these files at rest.
- A save backs up the existing file, writes a temporary file, flushes it, and replaces the target. This is a per-file safeguard, not a transaction spanning multiple files.
- There is no inter-process locking or database-level referential integrity.
- Users with operating-system access to the data directory can potentially read or modify the records.
- The application is not a multi-user server and does not coordinate simultaneous writes from multiple computers.
- The current app does not implement the target school VPN, central school server, device enrollment/revocation service, configurable offline authorization, synchronization, or Telix control plane.
- The finance module is a local payment/expense record and summary workflow; it is not a full accounting package.
- A consolidated student lifecycle audit timeline and academic-period fee allocation are not currently available.

Use synthetic records for development and acceptance testing. Do not use this local application for sensitive live school records without an appropriate deployment, access, backup, and privacy review.

## Diagnostics

The application configures operational logging and installs Python, thread, and Tkinter callback exception hooks. Diagnostic reports are written locally under the configured application-data `issue_log` directory when report creation succeeds. The UI displays the saved path for handled crash-report flows. Logs and reports may contain technical exception text; users must review and sanitize them before sharing. Diagnostics are not automatically uploaded or emailed.

## Installation and testing

- [Installation guide](documentations/InstallationREADME.md)
- [Manual desktop acceptance checklist](tests/manual_acceptance.md)
- [Current implementation reference](documentations/current_system/readme.md)

Run automated tests from the repository root:

```bash
python -m unittest discover -s tests -t .
```

Optional development checks are configured in `pyproject.toml`. Use the commands documented in the repository's CI workflow and verify their current status before describing a release as accepted. Automated tests do not replace manual desktop acceptance.

## Relationship to target architecture and V2

The approved target direction is a school-local deployment with isolated school environments, an authorized school network/VPN, controlled offline operation, device lifecycle management, and encrypted backup/recovery. These capabilities are not implemented by this desktop codebase. See the [System Blueprint](documentations/system_blueprint/README.md).

V2 is intended to retain V1 capabilities while extending continuity, device replacement/recovery, and additional school and family-facing workflows. V2 is not a replacement that removes V1 functionality. See [V2 direction](Telix%20School%20Management%20System%20V2.md).