# Target Architecture and Deployment Model

## Status

This document records the intended architecture direction. The current repository does not implement this topology. It contains a local Tkinter application backed by JSON files; see [Current System](../current_system/readme.md).

## 1. Architectural objective

TSMS is intended to provide a reliable school management platform while preserving each school's control over its operational environment and information. The target design is school-local first: each school has its own operational environment and data boundary. Connectivity to Telix central services supports authorized platform operations, not unrestricted access to school records.

## Application technology — Milestone 1 foundation

The Milestone 1 implementation establishes a server-based school-local
foundation rather than converting the current Tkinter interface into a network
client:

- **Backend:** Python and Django.
- **API:** Django REST Framework for authenticated client/server communication.
- **Authoritative database:** PostgreSQL hosted within the school's local environment.
- **Web client:** React with TypeScript and Tailwind CSS.
- **Deployment packaging:** Docker Compose as the initial repeatable school-local deployment baseline.
- **Background work:** introduce Redis and Celery when concrete asynchronous jobs justify them; do not add them by default before requirements exist.
- **Testing:** Django tests, pytest where appropriate, API integration tests, authorization/tenant-isolation tests, and deployment/restore acceptance tests.

The current Python/Tkinter + JSON desktop application remains the current implementation and a reference for existing domain workflows. It is not the intended final multi-device architecture. The PostgreSQL database on the school-local server is authoritative. An authorized laptop that becomes disconnected from the school server must use a separately designed, bounded local cache/queue and synchronization mechanism; it must not treat a copied full school database as an independent authority. The precise offline data subset and sync/conflict protocol require detailed design.

The stack is selected for the Milestone 1 foundation; this does not mean the
full school platform or production deployment is complete. Redis/Celery,
hosting/OS, mobile framework, VPN protocol, data import, and operational hardening
remain subject to separate requirements and detailed design. Refer to the
[Milestone 1 implementation guide](../milestone-1-foundation.md).

## 2. Logical components

### School environment

Each school deployment is expected to contain:

- A school-local application/server service responsible for school workflows and authoritative school data.
- A school-managed identity and authorization boundary for staff and other enabled user groups.
- A school data store and protected local backup capability.
- A network boundary and school VPN configuration for authorized clients.
- Device registration and policy enforcement.
- Local operation during approved connectivity interruptions.

A school's operational data must not be placed in a shared cross-school database namespace without enforceable tenant isolation and authorization. The intended default is a separate school environment and data boundary.

### Authorized client devices

Client devices connect to the school's environment over the configured school network/VPN. Each device must have a registered identity and a bounded authorization. Access must be revocable. Local offline operation is permitted only within the configured authorization period and scope.

### Telix platform services

Telix central services are intended to provide platform-level capabilities such as licensing, school deployment registration, device authorization coordination, support workflow, and recovery coordination. They must not be designed as an unrestricted tunnel into school computers.

### External services

Payment, messaging, email, and other integrations should be introduced only with explicit data-flow, consent, security, availability, and reconciliation requirements.

## 3. Trust boundaries

1. School-to-school: no implicit trust or shared access.
2. School-to-Telix: authenticated, encrypted, narrowly scoped platform communication.
3. Client-to-school: authenticated device and user access over an approved network path.
4. Offline device: locally enforced, time-bounded authorization with explicit expiry behaviour.
5. Backup-to-recovery: encrypted, school-bound artifacts restored only after authorization.

## 4. Deployment principles

- Provision a school environment with a unique school identity and data boundary.
- Configure the school's network and VPN as part of deployment.
- Enroll authorized devices and define their roles and permitted data scope.
- Set default offline authorization policy and allow school configuration within supported limits.
- Establish encrypted local backups and, where enabled, an authorized encrypted backup submission path.
- Verify connectivity loss, offline expiry, device revocation, backup restoration, and recovery before production handover.

Exact server sizing, operating system, VPN protocol, certificate authority, key rotation, hosting model, database schema, and high-availability design remain engineering decisions to be specified and reviewed.

## 5. Availability model

The school-local environment is the primary operational dependency for school workflows. Loss of internet access should not automatically disable local school operations while the school server and local network remain available. Authorized clients may continue offline only within the approved device authorization policy. If the school server itself is unavailable, recovery behaviour must be explicitly designed; this document does not assume that arbitrary devices can become authoritative servers.

## 6. Migration from the desktop implementation

The current JSON desktop application is a reference for existing business workflows, not a drop-in server. Migration requires:

- A documented source-data inventory and import process.
- Validation, normalization, duplicate detection, and conflict reporting.
- Mapping of current local roles to the approved target identity model.
- Verification of financial totals and academic history after import.
- A rollback and backup plan.
- User acceptance testing by each school before cutover.

No production migration should be performed solely on the basis of this high-level document.