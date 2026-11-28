# Project Structure

## Current runtime

The repository contains a modular Python desktop application. `main.py` and `python -m telix` enter the Tkinter application controller and authenticated workspace.

## Source packages

- `telix/ui/`: application shell, login, window configuration, tabs, widgets, and user feedback.
- `telix/authentication/`: local authentication, password hashing, sessions, fixed roles, authorization capabilities, and user management.
- `telix/students/`: student normalization, validation, repository, and services.
- `telix/teachers/`: teacher records and teacher-subject assignments.
- `telix/academics/`: academic records, academic structure, assessment profiles, and component scores.
- `telix/attendance/`: attendance repository, rules, and services.
- `telix/finance/`: finance repositories, payment/expense services, and summaries.
- `telix/reports/`: CSV export.
- `telix/services/`: service container and cross-domain operations.
- `telix/storage/`: JSON storage and repository abstractions.
- `telix/core/`: shared errors, validation, identifiers, text, search, number, and formatting helpers.
- `tests/`: unit, service, workflow, role, storage, and UI smoke tests.

## Runtime and persistence boundaries

The desktop UI invokes synchronous services in-process. Services read and write local JSON files. Each individual file save creates a backup, writes a temporary file, flushes it, and replaces the target. There is no cross-file transaction or inter-process lock. Multi-repository operations can therefore partially complete if a later file write fails.

## Current security boundary

Authentication and role-based authorization are implemented locally. Role-aware navigation is not the only enforcement point; protected services receive authorization context and check capabilities. Student access is scoped to the linked student record. These controls do not protect against direct access to local JSON files or source code.

## Target architecture boundary

The target school-local server, per-school isolation, VPN, multi-device offline authorization, device management, synchronization, and Telix platform services are not implemented here. The target architecture is documented in `documentations/system_blueprint/`. The V2 feature direction is not a description of current modules or a complete implementation specification.