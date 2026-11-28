# Security, Identity, Roles, and Access Control

## Status

This is the target security direction. The current desktop implementation has local accounts and five fixed roles, but it does not implement the full school-local network, device, or central platform security architecture.

## 1. Security objectives

- Preserve confidentiality, integrity, and availability of each school's records.
- Prevent one school from accessing another school's data.
- Ensure each user and device is authenticated and authorized.
- Limit Telix platform privileges to approved operational purposes.
- Make privileged and sensitive actions attributable and reviewable.
- Support safe operation and recovery during connectivity or device failures.

## 2. Identity domains

The target design distinguishes:

- **School user identity:** an individual authorized by a school to perform school workflows.
- **Device identity:** a registered device authorized to connect to a particular school environment.
- **School identity:** the tenant/deployment boundary that scopes records, users, devices, configuration, and backups.
- **Telix operator identity:** a platform-level identity with explicit Telix responsibilities.

These identities must not be interchangeable. A device being registered does not automatically authorize every user, and a Telix operator account does not automatically grant access to school records.

## 3. Role-based access control

Use role-based access control as a baseline, with explicit permissions and resource scope. A role determines permitted actions; the school and record relationship determine which records those actions can affect.

Target requirements:

- Enforce authorization in service/API boundaries, not only by hiding interface controls.
- Apply school scope to every data access and mutation.
- Apply additional scope for class, subject, assigned students, finance, and self-service relationships where applicable.
- Deny by default when role, school, device, or resource scope cannot be established.
- Separate account administration, finance approval, academic operations, and platform administration where required.
- Support temporary delegation only with a defined grantor, recipient, scope, start/end, reason, and audit record.
- Revoke access promptly when an account or device is disabled.

The current desktop roles (`SUPER_ADMIN`, `ADMIN`, `TEACHER`, `FINANCE_OFFICER`, `STUDENT`) are documented in [V1](../../Telix%20School%20Management%20System%20V1.md). They must not be assumed to be the final target role catalogue. The target role matrix and permission granularity require a separate approved specification.

## 4. Device authorization

A device must be registered to a school, hold a protected device credential, and receive a policy-bounded authorization. Device authorization must be revocable and have a defined expiry. Device secrets must not be stored in plaintext or copied into user-facing logs.

## 5. Offline authorization

Offline access is a bounded capability, not a permanent bypass. Each school should be able to configure its offline authorization period within supported platform limits. The deployment should establish a secure default. The implementation must define how the device checks expiry, what data remains available, what actions are blocked, and how it behaves if the device clock is manipulated or the authorization service cannot be reached.

## 6. Audit and accountability

The target system should record security-relevant events, including authentication outcomes, account/role changes, delegation grants, device enrollment/revocation, offline authorization changes, sensitive exports, backup creation/restoration, and privileged support actions. Audit events should identify actor, school, target, action, timestamp, outcome, and relevant approval reference without unnecessarily duplicating sensitive record contents.

## 7. Security controls requiring detailed design

Before implementation, specify password and MFA policy, session lifecycle, credential storage, key management, encryption in transit/at rest, secrets rotation, rate limiting, audit retention, backup key custody, incident response, and security testing. Obtain a threat model and independent review before production deployment.