# Roadmap and Release Boundaries

## Why this document exists

TSMS has a working local desktop implementation and a broader approved target architecture. These are different delivery stages and must be tracked separately so that plans are not mistaken for shipped capabilities.

## Current repository baseline

The current codebase implements a local Python/Tkinter application with JSON storage, five fixed local roles, school records, academics, assessments, attendance, finance, reports, CSV export, local logging, and exception diagnostics. See [Current System](../current_system/readme.md).

## Target school-local platform

The agreed direction includes a school-local server and school-specific data isolation; school network and VPN configured during deployment; authorized client devices and device lifecycle management; school-configurable offline authorization periods with secure defaults; local operations during approved connectivity interruptions; encrypted local backups and optional encrypted backup submission to Telix; controlled restoration and recovery coordination; temporary delegation and auditable privileged operations; and Telix platform administration without unrestricted remote control.

These are target requirements and are not present in the current desktop application.

## V1 functional requirements still outstanding

The current desktop implementation has daily attendance and manual payment entry. The following requirements remain part of the intended V1 functional scope but are **not implemented in the current code**:

- **Subject-specific attendance:** in addition to general/daily attendance, authorized users must be able to record and review a student's attendance for a particular subject/session. The final relationship to timetable/teacher assignments, duplicate key, and reporting rules require specification.
- **Payment statement extraction:** allow an authorized finance workflow to process a bank or mobile-money statement and identify candidate incoming transactions. A safe proposed workflow is to show extracted candidates to an authorized finance officer for review, matching, correction, and approval before any transaction is posted to student balances. Automatic posting of unverified extraction results is not recommended. Supported statement formats, reconciliation keys, duplicate detection, exception handling, and audit requirements remain to be specified and approved.

These are V1 requirements, not V2-only wishlist items. Until implemented and accepted, the current build must be described as daily attendance plus manual payment entry only.

## V2 direction

V2 is intended to include all V1 capabilities and add emergency continuity, device replacement/recovery, expanded user experiences, and additional school workflows. Potential student/parent portals, assignments, resources, timetables, communications, notifications, and expanded finance require detailed requirements and release acceptance criteria.

## Release gates

A capability should not be marked complete merely because a design document exists. Each release gate should include approved requirements and data ownership; architecture and threat-model review; implementation and migration plan; automated tests and negative authorization tests; manual acceptance by representative school roles; backup/restore and failure-mode tests where relevant; operational runbooks and support escalation; privacy and security review; and versioned release notes and deployment instructions.

## Change control

Maintain implementation status in the current-system documentation and roadmap. When a feature moves from target to implemented, link to relevant code and tests, update the user guide, and record the release. Do not silently rewrite a planned capability as current functionality.