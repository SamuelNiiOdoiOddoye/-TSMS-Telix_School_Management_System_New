# Data Model — Current JSON Model and Target Gaps

## Scope

This document describes the data model visible in the current repository. It is not a normalized target database schema. Current records are represented as dictionaries and persisted in JSON files through repositories and services.

## Current record domains

- **Users and authentication:** local user identifiers, name, email, phone, password hash, fixed V1 role, active state, timestamps, and optional linked student identifier.
- **Students:** student identifier, identity/contact details, class-related legacy fields, guardian details, medical information, fee amount, and lifecycle status.
- **Teachers:** teacher identifier, identity/contact details, subject/class-related fields, salary-related amount, and emergency contact.
- **Academic structure:** classes, subjects, academic years, terms, enrollments, and teacher-subject assignments.
- **Academic records:** student-linked subject scores with period identifiers/labels.
- **Assessments:** grading profiles/components and student component scores.
- **Attendance:** student attendance entries linked to the applicable enrollment and date.
- **Finance:** student payment entries and school expense entries, with summaries calculated by services.
- **Operational data:** local logs and diagnostic reports are stored outside the school-record JSON collections.

## Relationships and integrity

- Relationships are represented by stable identifiers and validated by application services; JSON files do not provide relational foreign keys.
- Student accounts must reference an existing student record, and authorization scopes their access to that record.
- Academic, assessment, attendance, enrollment, and teacher-assignment services validate related records and prevent specified duplicates or invalid references.
- Student removal performs linked cleanup across several repositories. Those writes are sequential, not a single database transaction.
- Per-file JSON writes create a backup and replace the target after writing a temporary file. There is no inter-process lock or cross-file transaction.

## Current finance boundary

The current application stores student payments and school expenses and calculates balances, credits, and summaries. It is not a complete general ledger or accounting system. Invoices, fee schedules, academic-period allocations, formal reconciliation, and full audit controls remain gaps.

## Security and privacy observations

- Passwords are stored as salted scrypt hashes.
- JSON record files are not encrypted at rest by the application.
- Authorization is enforced by local application services, but a person with direct file/source access can bypass application controls.
- Medical and other personal fields may exist in local records and require strict filesystem protection.

## Target model requirements

The future school-local architecture requires explicit school identity and isolation across users, records, devices, configuration, backups, and audit events. The target data model must define:

- School and deployment identity.
- Users, role assignments, scoped permissions, and temporary delegation.
- Device identity, authorization, revocation, and offline policy.
- Academic structure, student lifecycle, attendance, and assessments.
- Finance, payment reconciliation, invoices, receipts, and accounting boundaries.
- Audit events, backup metadata, key references, and recovery history.
- Retention, archival, deletion, and migration rules.

A relational schema, tenant enforcement strategy, conflict policy, and migration mapping must be approved before implementation. Do not infer these constraints from the existing JSON layout.