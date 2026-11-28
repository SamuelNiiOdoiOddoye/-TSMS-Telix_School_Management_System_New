# Legacy Data Compatibility and Migration Risks

## Purpose

This document defines the preservation requirements for migrating data from the
current JSON/Tkinter application to future PostgreSQL-based architecture. It
does not implement or authorize a database migration.

## Legacy collections

| JSON collection | Current purpose | Migration considerations |
| --- | --- | --- |
| `users.json` | Local application accounts and scrypt password hashes | Separate account identity from official school position. Preserve account and role history, then map the fixed legacy roles deliberately. Do not migrate plaintext passwords. |
| `student_records.json` | Student identity, status and guardian/medical fields | Retain all student and historical records. Add explicit stable IDs and relational constraints. Reassess sensitive-field handling and access. |
| `teacher_records.json` | Staff identity, role/subject text, salary and contact fields | Separate employment/position information from application permissions and application accounts. Preserve existing records and stable IDs. |
| `academic_records.json` | Student subject scores, term and academic-year display values | Preserve saved labels and stable subject/year/term IDs where present. Do not rewrite historical names after catalog renames. |
| `classes.json`, `subjects.json`, `academic_years.json`, `terms.json` | Managed academic catalogs | Map stable IDs, names and date constraints; add uniqueness and referential constraints in PostgreSQL. |
| `enrollments.json` | Effective-dated student/class/year history | Validate overlapping periods and academic-year boundaries. Preserve starts, ends and transfers. |
| `teacher_assignments.json` | Teacher-to-subject assignments by academic year | Preserve relationships and prevent deletion of referenced catalogs. |
| `attendance_records.json` | General/daily attendance by student, date and enrollment | Preserve daily attendance semantics. Subject-specific attendance requires a separate future model and does not replace this data. |
| `assessment_records.json`, `grading_profiles.json` | Assessment components, grading rules and scores | Preserve grading profile snapshots and component relationships. Validate totals and score bounds. |
| `payments.json`, `expenses.json` | Finance and ledger records | Preserve financial IDs, date/value semantics, retained credit and sequential history. Reconcile data before migration. |

## Legacy STUDENT role

The current `STUDENT` account role is authentication and authorization data,
not the definition of a student record. It must be handled differently:

- Student records remain required and must be preserved.
- Academic history, enrollments, assessments, attendance, fees and payments
  remain linked to student records.
- The future V1 account model has only School Administrator and School Staff
  application accounts.
- Student/parent application accounts belong to a later stage, not V1.
- Migration must archive or retire legacy student login accounts while retaining
  the student domain records and their relationships.
- The migration must not infer application privileges from official school
  position.

## Data directory compatibility

Current record files are in the project directory. Operational logs and issue
reports use the configured application-data directory. A migration plan must
inventory source/destination paths explicitly, preserve an untouched source
copy, and verify file ownership and permissions before import.

## Preservation rules

1. Never migrate directly into a production database without a verified backup
   and reversible import procedure.
2. Use synthetic copies for development and testing.
3. Do not silently discard malformed or non-normalizable records.
4. Preserve original records and backup files until migration validation and
   an approved retention period are complete.
5. Verify stable IDs, duplicate IDs, missing references and legacy key variants
   before generating PostgreSQL inserts.
6. Report and manually resolve ambiguous duplicate records instead of choosing
   the winner silently.
7. Validate every migrated record count and critical aggregate against the source.
8. Preserve historical display labels, especially academic-year and term names.
9. Password hashes are local legacy credentials, not portable secrets. Future
   identity migration requires a separately designed reset or credential
   transition process.

## Known migration risks

- No database constraints currently exist in the JSON system.
- Cross-file updates are sequential and can be partially completed.
- There is no inter-process file locking or conflict resolution.
- Legacy data may contain malformed values or unnormalized legacy key names.
- Duplicate/case-variant identifiers and stale references require source review.
- Payment balances and academic summaries can depend on full-file history.
- Student deletion rules may have left intentionally preserved or cleaned
  historical records, depending on the workflow used.
- File permissions and computer access controls differ from PostgreSQL RLS.
- The current role model may not map cleanly to future permission profiles.

## Future prerequisites

PostgreSQL migration will require a fixed source snapshot, schema and
constraints, migration scripts with dry-run/report modes, referential validation,
RLS design for school isolation, account-mapping approval, password-policy
decision, reconciliation reports, rollback and restoration procedures, and
independent backup verification.
