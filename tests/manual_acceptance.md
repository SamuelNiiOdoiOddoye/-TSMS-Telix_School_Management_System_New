# Manual Desktop Acceptance Checklist

Use this checklist only in a disposable copy of the repository with synthetic records. The application stores JSON files locally and creates per-file backups on writes. Do not test against live school data.

This checklist covers the **current desktop application only**. It does not verify the future school-local server, VPN, device lifecycle, offline authorization, synchronization, encrypted backup service, or Telix control plane.

## Environment and startup

- [ ] Confirm supported Python is installed and `python -m tkinter` opens a test window.
- [ ] Install the project in a clean virtual environment and launch from the repository root.
- [ ] Confirm the login screen appears before the protected workspace.
- [ ] Confirm missing or malformed local storage is reported rather than silently treated as an empty valid dataset.
- [ ] Confirm the first Super Admin bootstrap creates an account and refuses to replace an existing Super Admin.
- [ ] Confirm generated JSON data, backups, logs, and diagnostic reports are excluded from Git.

## Authentication, roles, and user management

- [ ] Confirm login has no role selector and derives the role from the account.
- [ ] Confirm unknown email, incorrect password, inactive account, and malformed login attempts do not reveal which account condition failed.
- [ ] Confirm account passwords are stored as salted scrypt hashes and are not displayed in user tables, reports, or normal logs.
- [ ] Test Super Admin, Admin, Teacher, Finance Officer, and Student accounts.
- [ ] Confirm each role sees only its intended tabs and service methods reject unauthorized direct calls.
- [ ] Confirm Student accounts require an existing linked student ID and cannot access another student's records.
- [ ] Confirm Admin cannot inspect or manage Admin/Super Admin accounts or create/promote a Super Admin.
- [ ] Confirm the last active Super Admin cannot be deactivated or demoted.
- [ ] Confirm a signed-in administrator cannot deactivate or change their own role.
- [ ] Confirm logout clears the session and returns to login.
- [ ] With `TELIX_ENABLE_DEMO_REGISTRATION` unset or set to `0`, confirm demo registration is unavailable.
- [ ] With `TELIX_ENABLE_DEMO_REGISTRATION=1` in a disposable environment, confirm registration creates only a Teacher account and has no role selector.
- [ ] Test demo bootstrap only with disposable records; confirm repeated bootstrap does not overwrite existing accounts or passwords.

## Student and teacher records

- [ ] Create synthetic student and teacher records with valid fields.
- [ ] Search for records by their identifiers and verify the correct record is selected.
- [ ] Update non-identifier fields and confirm changes persist.
- [ ] Attempt duplicate identifiers and confirm validation rejects them.
- [ ] Test student Active, Inactive, and Withdrawn states and explicit reactivation rules.
- [ ] Confirm deletion prompts and linked-record safeguards behave as intended.

## Academic setup, records, and assessments

- [ ] Create a synthetic class, subject, academic year, and term with valid dates.
- [ ] Add an enrollment and verify its student/class/year identifiers.
- [ ] Assign a teacher to a subject for an academic year; confirm duplicate assignments are rejected.
- [ ] Confirm referenced teachers, subjects, and academic years cannot be deleted while protected assignments exist.
- [ ] Add academic records and verify student, subject, term, and year associations.
- [ ] Confirm period summaries and averages are correct.
- [ ] Rename a catalog label and confirm saved historical display labels remain as designed.
- [ ] Configure weighted assessment components and grading bands; verify calculated scores and grades.
- [ ] Export assessment report rows to CSV and verify headings and values.

## Attendance

- [ ] Record Present, Absent, Late, and Excused attendance for a valid enrolled student.
- [ ] Confirm duplicate student/date records are rejected.
- [ ] Confirm attendance outside the enrollment or academic-year dates is rejected.
- [ ] Confirm Present and Late count as attended and Excused is excluded from the percentage denominator.
- [ ] Update and delete an attendance record and verify history and summary refresh.
- [ ] Confirm attendance reports respect role and student scope.

## Finance and reports

- [ ] Record partial student payments and verify received amount and outstanding balance.
- [ ] Record overpayment and verify excess is represented as student credit.
- [ ] Update a payment and confirm balances recalculate.
- [ ] Add, update, and delete a categorized expense and verify summaries recalculate.
- [ ] Confirm salary and other expenses are included in the displayed summary as implemented.
- [ ] Filter reports independently by student, teacher, academic period, attendance, and finance criteria.
- [ ] Confirm unmatched filters show an empty state rather than stale rows.
- [ ] Export visible report rows to CSV and inspect the output using synthetic data only.
- [ ] Confirm finance and student reports are restricted to authorized roles and records.

## Storage and recovery safeguards

- [ ] Confirm each successful save creates a pre-write backup when the target file already exists.
- [ ] Confirm writes use a temporary file and replace the target after successful serialization.
- [ ] Simulate malformed JSON and confirm the application reports a storage error.
- [ ] Simulate a write failure and confirm temporary files are cleaned up where possible.
- [ ] Confirm multi-file operations are understood to be sequential and not transactional.
- [ ] Restore a copied JSON file manually in a disposable test environment and verify the application can read it.
- [ ] Confirm no real school records are used in the test.

## Logging and diagnostic reports

- [ ] Launch the app and confirm operational logs are created in the configured application-data location.
- [ ] Trigger a controlled Tkinter callback exception in a disposable development environment and confirm a diagnostic report is written when the destination is writable.
- [ ] Trigger a controlled unhandled Python exception through a test harness and confirm the exception hook records a report.
- [ ] Confirm the user-facing message displays the saved report path when report creation succeeds.
- [ ] Make the diagnostic directory unavailable in a disposable test and confirm the app does not falsely claim a report was saved.
- [ ] Inspect generated logs and reports for passwords, school-record contents, or unnecessary personal data; fix any leak before release.
- [ ] Confirm logs and diagnostic reports are excluded from Git.
- [ ] Confirm reports are not automatically uploaded or emailed.

## Full workflow and regression

- [ ] Close and relaunch the application; verify synthetic records persist.
- [ ] Attempt to delete a student with linked payment history and confirm the documented safeguard.
- [ ] Remove synthetic dependencies in the correct order and verify linked cleanup.
- [ ] Confirm unrelated synthetic records remain unchanged.
- [ ] Log out, log in again, and confirm deleted records do not reappear.
- [ ] Run the automated test suite: `python -m unittest discover -s tests -t .`.
- [ ] Review the current CI run and required quality checks.

## Target architecture — separate future acceptance

The following are not testable in the current desktop build and must not be marked accepted based on this checklist:

- [ ] Separate school environments and enforceable school-to-school isolation.
- [ ] School-local server deployment and network segmentation.
- [ ] School VPN provisioning and credential/key rotation.
- [ ] Device enrollment, authorization, suspension, revocation, and decommissioning.
- [ ] School-configurable offline authorization limits and secure expiry enforcement.
- [ ] Offline synchronization, duplicate detection, and conflict resolution.
- [ ] Encrypted school backups and optional encrypted submission to Telix.
- [ ] Authorized restoration and device replacement/recovery.
- [ ] Temporary delegation and auditable privileged support actions.
- [ ] Parent/student portal and expanded V2 workflows.

These require separate architecture, security, deployment, and user acceptance plans.
## Target requirements — not executable against current desktop build

The following scenarios are planning acceptance criteria only. They must not be treated as tests that the current application can pass:

- Account creation selects School Administrator or School Staff, then an official position; selecting Other reveals a custom title field.
- Account summary displays access category and official position separately (for example, School Administrator / Head of Academics).
- Position title does not itself grant access; permissions are independently assigned and enforced at service/API boundaries.
- Student is not offered as a target staff account category while student records and student-related workflows remain available.
- General/daily attendance and subject-specific attendance can be recorded and reported distinctly.
- Bank/mobile-money statement extraction produces candidate transactions for authorized finance-officer review and approval before posting; duplicate and unmatched transactions are handled safely.
- When internet is unavailable but the school LAN/server is reachable, the laptop validates locally and does not consume an emergency extension solely because internet is down.
- When the laptop is isolated from the school server and offline authorization expires, an authorized local emergency re-authorization can be issued with device binding, expiry, replay protection, audit, and configurable second-administrator approval for sensitive cases.
- Emergency extension duration and approval policy are deployment-configurable.

