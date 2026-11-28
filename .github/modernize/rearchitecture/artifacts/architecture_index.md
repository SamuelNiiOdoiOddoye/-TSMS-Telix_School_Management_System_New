# Architecture Assessment Index

## Purpose and scope

This index describes the current modular desktop implementation and the separately documented target school-local architecture. It is an assessment of repository structure and behaviour, not a claim that the future deployment model has been built.

## Global artifacts

- [Project structure](./project-structure.md)
- [Technology stack](./tech-stack.md)
- [Observed data model](./data-model.md)
- [Unit graph](./unit_graph.yaml)
- [Migration boundary](./migration_boundary.yaml)
- [Wire contracts](./wire_contracts.yaml)
- [Shared modules](./shared_modules.yaml)
- [Cross-unit state](./cross_unit_state.yaml)

## Unit artifacts

| Unit | Behaviour | Bindings | Decomposition |
|---|---|---|---|
| Startup | [behaviour](./units/startup/behavior.yaml) | [bindings](./units/startup/bindings.yaml) | [decomposition](./units/startup/unit_decomposition.yaml) |
| Dashboard | [behaviour](./units/dashboard/behavior.yaml) | [bindings](./units/dashboard/bindings.yaml) | [decomposition](./units/dashboard/unit_decomposition.yaml) |
| Student records | [behaviour](./units/student-records/behavior.yaml) | [bindings](./units/student-records/bindings.yaml) | [decomposition](./units/student-records/unit_decomposition.yaml) |
| Teacher records | [behaviour](./units/teacher-records/behavior.yaml) | [bindings](./units/teacher-records/bindings.yaml) | [decomposition](./units/teacher-records/unit_decomposition.yaml) |
| Academic records | [behaviour](./units/academic-records/behavior.yaml) | [bindings](./units/academic-records/bindings.yaml) | [decomposition](./units/academic-records/unit_decomposition.yaml) |
| Reports | [behaviour](./units/reports/behavior.yaml) | [bindings](./units/reports/bindings.yaml) | [decomposition](./units/reports/unit_decomposition.yaml) |
| Finance | [behaviour](./units/finance/behavior.yaml) | [bindings](./units/finance/bindings.yaml) | [decomposition](./units/finance/unit_decomposition.yaml) |

The unit artifacts are scoped to the units represented when the assessment was generated. They are not a complete inventory of all current modules; authentication, attendance, academic setup, assessments, and user management also exist in the source tree.

## Verified current implementation

- Local Tkinter desktop UI with login and logout.
- Five fixed roles: `SUPER_ADMIN`, `ADMIN`, `TEACHER`, `FINANCE_OFFICER`, and `STUDENT`.
- Local authentication with salted scrypt password hashes and in-memory sessions.
- Role/capability checks at service boundaries, including student-account record scoping.
- Student, teacher, academic setup, academic records, assessments, attendance, finance, reports, CSV export, and dashboard workflows.
- JSON persistence with pre-write backups and temporary-file replacement per file.
- Local operational logging and Python/thread/Tkinter exception diagnostic hooks.

## Important limitations

The current runtime is not a hosted or networked multi-user platform. It has no school tenant isolation, school server, VPN configuration, device enrollment/revocation service, configurable offline authorization, synchronization, relational database, cross-file transaction, inter-process lock, or encryption-at-rest implementation for JSON records.

## Target direction

The approved direction is a school-local operational backbone with per-school data isolation, school network/VPN configured during deployment, authorized devices, configurable offline authorization periods, device revocation/replacement, encrypted backups, and controlled recovery. Telix central services support licensing, authorized platform administration, device authorization, support, and recovery coordination without unrestricted remote control of school computers.

The target architecture is documented under `documentations/system_blueprint/`. Django/PostgreSQL and multi-tenancy are target design considerations, not dependencies or implemented runtime components in this repository. V2 is a product direction and must retain V1 capabilities.

## Assessment cautions

- Distinguish code-observed behaviour from target requirements.
- Existing JSON normalizers, validators, and tests are candidate references for migration, not proof that data can be imported without transformation.
- Define import validation, duplicate/conflict handling, audit preservation, and rollback before migration.
- Do not delete, rewrite, or migrate local school data as part of architecture documentation work.