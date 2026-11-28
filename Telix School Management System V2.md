# Telix School Management System — V2 Direction

## Purpose

V2 is the next major evolution of TSMS. It is intended to **include and preserve the capabilities delivered by V1**, while adding broader access, continuity, recovery, and operational capabilities. V2 is not a stripped-down replacement for V1.

This document is a product direction and planning baseline. Items below are not claims of implementation or a finalized release specification.

## Core continuity requirement

A critical V2 scenario is school operation during an emergency in which an authorized device is damaged, lost, replaced, or unavailable. A school must be able to enroll and authorize a replacement device through a controlled recovery process, restore the appropriate school context and data, and revoke the old device. Recovery must not permit two devices to impersonate the same active identity or bypass school authorization.

The replacement workflow must preserve the school's data boundary, device accountability, configured offline policy, and audit history. Recovery must not grant Telix unrestricted access to school data or computers.

## Capabilities to extend

### School operations and administration

- Retain V1 student, teacher, academic setup, enrollment, assessment, attendance, finance, dashboard, and reporting workflows.
- Extend school configuration for identity, branding, academic calendars, terms, holidays, and supported accessibility preferences.
- Improve operational reports, exports, printable records, and lifecycle history.
- Provide more complete fee schedules, invoice/receipt handling, period allocation, and finance reporting subject to accounting requirements.

### Role-based user experiences

- Provide separate, least-privilege experiences for School Administrators and School Staff, with official school positions recorded separately from application access category. Student and parent/guardian portals are deferred product capabilities requiring separate approval; student records remain core school data.
- Support parent/guardian relationships to one or more enrolled students.
- Allow students and parents to view only the information authorized for their relationship and school policy.
- Provide controlled communication, enquiries, meeting requests, notices, and school announcements.

### Teaching and learning

- Teacher assignments, class and subject views, teaching resources, assignments, projects, and grading.
- Student access to assigned work, learning resources, assessment results, and permitted academic history.
- Timetables, school events, holidays, and relevant notifications.
- Configurable report cards, grading rules, averages, and printable/exportable outputs.

### Finance and administration

- Fee schedules, invoices, payment history, outstanding balances, receipts, expenses, and financial reports.
- Payment integrations and donation workflows only after security, reconciliation, compliance, and operational requirements are specified.
- Notifications for due fees, receipts, approvals, and relevant school events.

### Platform and infrastructure

- School-local server deployment with school-specific data isolation.
- School network and VPN configured as part of deployment.
- Device enrollment, authorization, revocation, replacement, and recovery.
- Configurable offline authorization periods, with safe local operation during an authorized outage.
- Encrypted school backups and controlled restoration.
- Telix central services for licensing, authorized administration, device authorization, support, and recovery coordination without unrestricted remote control.

## Account model direction

The school account model uses two primary application access categories: **School Administrator** and **School Staff**. The person's official school position is a separate field selected from a category-appropriate list, with an **Other** option that reveals a free-text title. Specialist positions such as Head of Academics, Mathematics Teacher, Finance Officer, School Nurse, and Librarian are not separate primary account categories. Access is assigned through configurable permission profiles and granular permissions, independently of the position title. Student is not part of this intended staff account model; student/parent-facing accounts remain deferred. Student records and all relevant school workflows are retained.

## Design constraints

1. Each school's records, users, keys, backups, and operational environment must remain isolated.
2. School administrators retain authority over school operations and school-level user administration.
3. Telix personnel receive only explicitly authorized support or platform privileges; access is scoped, time-limited where practical, and auditable.
4. Offline authorization duration is configurable by the school within supported policy limits. Deployment establishes the school's network/VPN defaults.
5. Device revocation must prevent future access and must propagate when connectivity is restored; local offline expiry behaviour must be explicit.
6. Device replacement must include identity verification, authorization, restoration, and old-device revocation.
7. Data synchronization must define conflict handling, duplicate prevention, retry, and recovery before implementation.
8. Security, backup, and recovery behaviour must be tested before production use.

## Suggested delivery sequence

- **Foundation:** finalize architecture, threat model, data model, identity boundaries, deployment model, and recovery requirements.
- **School-local core:** implement school server, isolated school data, authorized clients, network/VPN setup, and retained V1 workflows.
- **Resilience:** implement offline authorization, encrypted backups, device revocation, replacement, and recovery.
- **Extended experiences:** implement parent/student access, richer teaching workflows, communication, and expanded finance.
- **Operational readiness:** monitoring, support procedures, security review, migration, acceptance, and deployment documentation.

The sequence is indicative. Detailed acceptance criteria and release gates must be approved before work is scheduled.