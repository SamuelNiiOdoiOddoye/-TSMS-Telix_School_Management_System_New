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

## 3A. School account categories, official positions, and permissions

The target school account model has exactly two primary application access categories:

1. **School Administrator**
2. **School Staff**

The account's application access category is separate from the person's official position in the school. The account record and user-facing account details should make both visible, for example:

| Application access category | Official school position | Meaning |
|---|---|---|
| School Administrator | Head of Academics | Administrator access profile; official school appointment is Head of Academics |
| School Administrator | Headteacher / Principal | Administrator access profile; official position is Headteacher / Principal |
| School Staff | Mathematics Teacher | Staff access profile; official position is Mathematics Teacher |
| School Staff | Finance Officer | Staff access profile; official position is Finance Officer |
| School Staff | School Nurse | Staff access profile; official position is School Nurse |
| School Staff | Librarian | Staff access profile; official position is Librarian |

### Account creation sequence

1. The authorized account creator selects **School Administrator** or **School Staff**.
2. The creator selects an official position from the corresponding position list.
3. Each list includes **Other**. Selecting it reveals a required free-text field for the school's own official position title.
4. The creator assigns a permission profile and, where enabled, individual permissions and resource scopes.
5. The interface displays both the access category and official position in the account summary and confirmation step.

Position catalogues should include common school appointments but remain maintainable by authorized school administrators within platform rules. Suggested administrator positions include Headteacher/Principal, Deputy Headteacher, Head of Academics, Head of Administration, and Head of School Operations. Suggested staff positions include Teacher, Subject Teacher, Class Teacher, Finance Officer, Accounts Assistant, School Nurse, Librarian, ICT Officer, Records Officer, Guidance Counsellor, Laboratory Technician, and Administrative Assistant. These are examples, not an immutable global catalogue.

**A position title does not itself grant permissions.** A Head of Academics may receive an academic-administration permission profile; a Finance Officer may receive finance permissions; a School Nurse may receive access to explicitly approved health-related fields. Those permissions must be assigned and enforced separately. Avoid creating a separate primary account category for every specialist job title.

Student records remain essential domain records and must continue to support enrollment, academics, assessment, attendance, finance, and reporting. Student is not part of the intended school staff account model. Student/parent-facing portal identities are deferred for separate product decisions. The current desktop code still implements a STUDENT role; its removal from code, existing account compatibility, account creation, demo setup, and tests is explicitly deferred to a separate code-change task and is not part of this documentation update.

### Permission model

Permission profiles should be configurable, composable where safe, and scoped to the school, branch, class, subject, workflow, and record fields as applicable. At minimum, the target model must distinguish account/role administration, academic setup, teaching and assessment, attendance, finance entry, finance approval, student-record administration, sensitive student information, reports/exports, and system configuration. A user may hold more than one approved responsibility, but the resulting permissions must be visible, reviewable, and auditable. Deny by default and test both allowed and denied access at service/API boundaries.

## 4. Device authorization

A device must be registered to a school, hold a protected device credential, and receive a policy-bounded authorization. Device authorization must be revocable and have a defined expiry. Device secrets must not be stored in plaintext or copied into user-facing logs.

## 5. Offline authorization

Offline access is a bounded capability, not a permanent bypass. Each school should be able to configure its offline authorization period within supported platform limits. The deployment should establish a secure default. The implementation must define how the device checks expiry, what data remains available, what actions are blocked, and how it behaves if the device clock is manipulated or the authorization service cannot be reached.

## 6. Audit and accountability

The target system should record security-relevant events, including authentication outcomes, account/role changes, delegation grants, device enrollment/revocation, offline authorization changes, sensitive exports, backup creation/restoration, and privileged support actions. Audit events should identify actor, school, target, action, timestamp, outcome, and relevant approval reference without unnecessarily duplicating sensitive record contents.

## 7. Security controls requiring detailed design

Before implementation, specify password and MFA policy, session lifecycle, credential storage, key management, encryption in transit/at rest, secrets rotation, rate limiting, audit retention, backup key custody, incident response, and security testing. Obtain a threat model and independent review before production deployment.