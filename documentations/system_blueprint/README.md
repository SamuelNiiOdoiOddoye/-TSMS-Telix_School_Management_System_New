# TSMS System Blueprint

## Purpose

The System Blueprint records the agreed target design for the Telix School Management System. It is the architectural reference for future implementation and deployment, not a claim that every described component exists in the current repository.

## Architecture boundary

The repository currently contains a single-computer Python/Tkinter application with JSON persistence. The target system is intended to provide a school-local operational backbone, with each school environment isolated from other schools. Authorized devices should connect to their school's environment through its configured network and VPN. Supported offline operation must be governed by school-configurable authorization periods and device policy.

Telix's central services are intended for authorized platform administration, licensing, device authorization, support, and recovery coordination. They must not become an unrestricted remote-control channel into school computers or school records.

## Blueprint documents

- [Target architecture and deployment model](target-architecture.md)
- [Security, identity, roles, and authorization](security-and-access-control.md)
- [Network, VPN, offline operation, and device lifecycle](network-offline-device-management.md)
- [Backup, restoration, and disaster recovery](backup-recovery.md)
- [Roadmap and release boundaries](roadmap-and-release-boundaries.md)

## Design principles

- **School data isolation:** one school's data and operational environment must not be exposed to another school.
- **School authority:** school administrators control school-level users, operational settings, and approved offline policy within platform constraints.
- **Least privilege:** users, devices, and Telix personnel receive only the access required for an authorized task.
- **Offline resilience:** loss of internet connectivity must not automatically stop authorized local school operations during the configured offline authorization period.
- **Explicit trust:** devices are enrolled, authorized, monitored for policy status, and revocable.
- **Recoverability:** device replacement and school recovery must be deliberate, auditable processes.
- **No silent remote access:** Telix support does not imply permission to inspect or control school devices or records.
- **Implementation honesty:** current code, target architecture, and proposed work are labelled separately.

## Decision status

Documents should distinguish approved decisions from unresolved implementation detail. The school-local backbone, per-school isolation, VPN as the default deployment network, configurable offline authorization, device revocation, encrypted backups, and controlled recovery are approved design directions. The two-category school account model, separate official-position field, and permission profiles are also agreed target requirements. The Django/DRF, PostgreSQL, React/TypeScript, Tailwind, and Docker Compose stack is selected for the Milestone 1 foundation, now implemented alongside the legacy desktop runtime. This does not complete school workflows, operational security, or production topology. Redis/Celery and mobile-client choices remain conditional. Detailed protocols, cryptographic key lifecycle, exact retention periods, synchronization conflict rules, and final service topology require implementation-level specification and review.

## Related references

- [Documentation library](../README.md)
- [Current implementation](../current_system/readme.md)
- [V1 scope](../../Telix%20School%20Management%20System%20V1.md)
- [V2 direction](../../Telix%20School%20Management%20System%20V2.md)
- [Architecture assessment](../../.github/modernize/rearchitecture/artifacts/architecture_index.md)