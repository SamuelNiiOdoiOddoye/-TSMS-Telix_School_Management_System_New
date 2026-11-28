# TSMS Documentation Library

This directory is the documentation entry point for the Telix School Management System (TSMS). It separates the **intended platform design**, the **application that currently exists in this repository**, and **practical operating guidance**.

> **Important status distinction:** The checked-in V1 application is a local Python/Tkinter desktop program backed by JSON files. The school-local server, school VPN, multi-device offline authorization, device lifecycle management, and Telix control-plane architecture described in the blueprint are target architecture and are not implemented by this desktop codebase.

## Documentation areas

| Area | Location | Purpose |
|---|---|---|
| System blueprint | [system_blueprint/](system_blueprint/README.md) | Approved and proposed target architecture, security, networking, offline operation, device lifecycle, recovery, and roadmap |
| Current system | [current_system/](current_system/readme.md) | Verified description of the code in this repository, including modules, roles, storage, limitations, and test approach |
| Guides | [guides/](guides/readme.md) | Practical guidance for school users, school IT administrators, and authorized Telix personnel |
| Installation | [InstallationREADME.md](InstallationREADME.md) | Set up and run the current local desktop application |
| Screenshots | [Screenshots/](Screenshots/) | Reference screenshots of the desktop interface |

## Audience-specific guide entry points

The `guides/` directory contains the full task-oriented guides. The following directories provide focused entry points for each audience:

- [School users](guides/school_users/readme.md)
- [School IT administrators](guides/school_it_administrators/readme.md)
- [Telix team](guides/telix_team/readme.md)

The synthetic CSV fixtures used for demonstrations and testing are documented separately in [test_files](../test_files/README.md). They are not production school records.

## Related project documents

- [Repository overview](../README.md)
- [V1 implementation and scope](../Telix%20School%20Management%20System%20V1.md)
- [V2 direction and deferred capabilities](../Telix%20School%20Management%20System%20V2.md)
- [Manual desktop acceptance checklist](../tests/manual_acceptance.md)
- [Architecture assessment artifacts](../.github/modernize/rearchitecture/artifacts/architecture_index.md)
- [Changelog](../CHANGELOG.md)

## Current delivery status at a glance

| Capability | Current desktop build | Target / roadmap status |
|---|---|---|
| Student and teacher records | Implemented | Retained in the target platform |
| Academic setup, enrollment, teacher assignments | Implemented | Retained and extended |
| Academic records and assessment grading | Implemented | Retained and extended |
| Daily attendance | Implemented | Retained |
| Subject-specific attendance | Not implemented | V1 requirement; design and implementation pending |
| Manual payment and expense entry | Implemented | Retained |
| Payment statement extraction/import | Not implemented | V1 requirement; workflow specification pending |
| Local login and fixed roles | Implemented | To be replaced/refined by target school identity and permissions model |
| School Administrator / School Staff with official positions | Not implemented | Agreed target account model |
| School-local server, API, PostgreSQL, multi-device access | Not implemented | Target platform; recommended stack pending formal approval |
| LAN-first operation and bounded offline authorization | Not implemented | Agreed target behaviour; detailed limits configurable at deployment |

The current implementation and target design must be read together. A feature being listed in a blueprint or roadmap does not mean it exists in the checked-in application.

## Status vocabulary

- **Implemented** — present in the checked-in application code.
- **Verified** — tested against a stated acceptance criterion.
- **Partially implemented** — some required behaviour exists, but the complete requirement does not.
- **Agreed target** — an approved design direction that is not necessarily implemented.
- **Proposed** — a candidate design that still requires a decision.
- **Deferred** — intentionally postponed to a later phase.
- **Not implemented** — not present in the current application.

Do not use “V1” by itself to imply implementation. Where ambiguity is possible, write **current desktop implementation** or **target school-local architecture**.

## Documentation maintenance rules

1. Keep current-system claims grounded in code and tests.
2. Label planned infrastructure and future capabilities as target or planned.
3. Update the relevant blueprint and current-system documents when an architectural decision or implementation changes.
4. Keep instructions safe: use synthetic data for testing and never share school JSON files, credentials, or unreviewed diagnostic reports.
5. Preserve this directory structure unless a deliberate documentation change is agreed.

---
*Telix School Management System — Documentation and Technical Reference.*