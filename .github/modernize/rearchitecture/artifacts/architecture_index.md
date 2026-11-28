# Architecture Assessment Index

## Purpose and scope

This index describes the current modular desktop implementation and the separately documented target school-local architecture. It is an assessment of repository structure and behaviour, not a claim that the future deployment model has been built.

The current runtime is a Python/Tkinter desktop application backed by local JSON files. The unit graph is a source inventory of current code. The recommended future stack and target service boundaries are documented separately and remain subject to the decision status stated in the target architecture.

## Global artifacts

- [Project structure](./project-structure.md)
- [Technology stack and target recommendation](./tech-stack.md)
- [Observed data model](./data-model.md)
- [Complete current unit graph](./unit_graph.yaml)
- [Migration boundary](./migration_boundary.yaml)
- [Current and target wire contracts](./wire_contracts.yaml)
- [Shared modules](./shared_modules.yaml)
- [Cross-unit state](./cross_unit_state.yaml)

## Current source units

| Unit | Main source anchors | Current responsibility |
|---|---|---|
| Startup | `main.py`, `telix/__main__.py`, `telix/ui/app.py` | Compose services, build desktop shell, initialize tabs |
| Authentication | `telix/authentication/` | Password verification, local sessions, fixed role checks |
| User management | `telix/authentication/user_management.py`, `telix/ui/tabs/users.py` | Create, update, activate/deactivate local accounts |
| Dashboard | `telix/ui/tabs/dashboard.py` | School and finance summary |
| Student records | `telix/students/`, `telix/ui/tabs/students.py` | Student records and lifecycle actions |
| Teacher records | `telix/teachers/`, `telix/ui/tabs/teachers.py` | Teacher records |
| Academic setup | `telix/academics/structure_*.py`, `telix/ui/tabs/academic_setup.py` | Classes, subjects, years, terms, enrollments, assignments |
| Academic records | `telix/academics/service.py`, `telix/ui/tabs/academics.py` | Student subject scores and academic records |
| Assessments | `telix/academics/assessment_*.py`, `telix/ui/tabs/assessments.py` | Grading profiles, components, component scores |
| Attendance | `telix/attendance/`, `telix/ui/tabs/attendance.py` | General/daily attendance |
| Reports | `telix/reports/`, `telix/ui/tabs/reports.py` | Filtered reports and CSV export |
| Finance | `telix/finance/`, `telix/ui/tabs/finance.py` | Manual payments, expenses, and summaries |

The unit graph includes all major workflow areas found in the current source tree. It is still an architectural inventory, not a final microservice decomposition or target Django app map.

## Detailed per-unit artifacts

Each current source unit has behaviour, binding, and decomposition records. These describe the legacy implementation and candidate migration boundaries; they are not final Django app boundaries.

| Unit | Behaviour | Bindings | Decomposition |
|---|---|---|---|
| Startup | [behaviour](./units/startup/behavior.yaml) | [bindings](./units/startup/bindings.yaml) | [decomposition](./units/startup/unit_decomposition.yaml) |
| Authentication | [behaviour](./units/authentication/behavior.yaml) | [bindings](./units/authentication/bindings.yaml) | [decomposition](./units/authentication/unit_decomposition.yaml) |
| User management | [behaviour](./units/user-management/behavior.yaml) | [bindings](./units/user-management/bindings.yaml) | [decomposition](./units/user-management/unit_decomposition.yaml) |
| Dashboard | [behaviour](./units/dashboard/behavior.yaml) | [bindings](./units/dashboard/bindings.yaml) | [decomposition](./units/dashboard/unit_decomposition.yaml) |
| Student records | [behaviour](./units/student-records/behavior.yaml) | [bindings](./units/student-records/bindings.yaml) | [decomposition](./units/student-records/unit_decomposition.yaml) |
| Teacher records | [behaviour](./units/teacher-records/behavior.yaml) | [bindings](./units/teacher-records/bindings.yaml) | [decomposition](./units/teacher-records/unit_decomposition.yaml) |
| Academic setup | [behaviour](./units/academic-setup/behavior.yaml) | [bindings](./units/academic-setup/bindings.yaml) | [decomposition](./units/academic-setup/unit_decomposition.yaml) |
| Academic records | [behaviour](./units/academic-records/behavior.yaml) | [bindings](./units/academic-records/bindings.yaml) | [decomposition](./units/academic-records/unit_decomposition.yaml) |
| Assessments | [behaviour](./units/assessments/behavior.yaml) | [bindings](./units/assessments/bindings.yaml) | [decomposition](./units/assessments/unit_decomposition.yaml) |
| Attendance | [behaviour](./units/attendance/behavior.yaml) | [bindings](./units/attendance/bindings.yaml) | [decomposition](./units/attendance/unit_decomposition.yaml) |
| Reports | [behaviour](./units/reports/behavior.yaml) | [bindings](./units/reports/bindings.yaml) | [decomposition](./units/reports/unit_decomposition.yaml) |
| Finance | [behaviour](./units/finance/behavior.yaml) | [bindings](./units/finance/bindings.yaml) | [decomposition](./units/finance/unit_decomposition.yaml) |

## Verified current implementation

- Local Tkinter desktop UI with login and logout.
- Five fixed current-code roles: `SUPER_ADMIN`, `ADMIN`, `TEACHER`, `FINANCE_OFFICER`, and `STUDENT`.
- Local authentication with salted scrypt password hashes and in-memory sessions.
- Role/capability checks at service boundaries, including student-account record scoping.
- Student, teacher, academic setup, academic records, assessments, daily attendance, finance, reports, CSV export, and dashboard workflows.
- JSON persistence with pre-write backups and temporary-file replacement per file.
- Local operational logging and Python/thread/Tkinter exception diagnostic hooks.

Current daily attendance does not include subject/session attendance. Current finance entry is manual and has no statement extraction/import.

## Agreed target requirements

- A school-local operational backbone with a separate school data and authorization boundary.
- School LAN reachability is sufficient for local device authorization when internet connectivity is unavailable.
- A laptop isolated from the school server uses bounded offline authorization and, after expiry, a controlled local emergency re-authorization mechanism.
- Emergency re-authorization is device-bound, signed, time-limited, replay-protected, and audited. Second-administrator approval for sensitive operations and extension duration are configurable at deployment.
- The target school account model has two primary access categories: School Administrator and School Staff. Official school position is a separate field, with an Other/custom-title option. Permissions are configured independently of position title.
- Student records and student workflows remain; Student is not part of the intended staff account model. Removing the current code role is deferred to a separate code-change task.
- Subject-specific attendance and payment statement extraction are V1 requirements not yet implemented.

## Recommended technology direction — pending explicit approval

Python/Django, Django REST Framework, PostgreSQL, React/TypeScript, Tailwind CSS, and Docker Compose are the current recommendation for the school-local platform. Redis/Celery are conditional on demonstrated background-job needs. This is not the current runtime and is not yet a final approved dependency baseline. See [technology stack](./tech-stack.md) and the [target architecture](../../../../documentations/system_blueprint/target-architecture.md).

## Important limitations

The current runtime has no school tenant isolation, school server, VPN configuration, device enrollment/revocation service, configurable offline authorization, synchronization, relational database, cross-file transaction, inter-process lock, or encryption-at-rest implementation for JSON records.

## Assessment cautions

- Distinguish code-observed behaviour from target requirements.
- Existing JSON normalizers, validators, and tests are candidate references for migration, not proof that data can be imported without transformation.
- Define import validation, duplicate/conflict handling, audit preservation, and rollback before migration.
- Do not delete, rewrite, or migrate local school data as part of architecture documentation work.
