# School IT Administrator Guide

## 1. Scope

This guide covers administration of the current local desktop application and identifies the boundary between that application and the future school-local deployment architecture.

## 2. Current desktop installation

Follow [InstallationREADME.md](../InstallationREADME.md). Install a supported Python version with Tkinter, use a virtual environment, install the repository requirements, and launch from the repository root. Verify the Tkinter installation before troubleshooting application code.

Create the first local Super Admin with:

```bash
python -m telix.bootstrap_admin
```

Do not store credentials in documentation, scripts, screenshots, or shared notes. Do not run demo-account bootstrap commands against live school data.

## 3. Account administration

Use the User Management tab. Super Admins can manage the supported current-code V1 roles. Admins can manage Teacher, Finance Officer, and Student accounts, but cannot inspect or manage Super Admin/Admin accounts or promote themselves. Student accounts must be linked to an existing student record. This is a description of the present code only. The agreed target account model uses School Administrator and School Staff as the two primary access categories, with a separate official school position and configurable permissions. Student is not intended as an available school account category in that target model; student records and workflows remain. Do not attempt to implement that change through documentation or manual data edits.

Disable accounts when access is no longer required. The application protects the last active Super Admin from deactivation or demotion. This local role system does not replace operating-system security.

### Target account setup model — not implemented

When the future account workflow is implemented, account creation should proceed in this order:

1. Select **School Administrator** or **School Staff** as the application access category.
2. Select the person's official position from the list associated with that category.
3. If **Other** is selected, enter the school's official title in a text field.
4. Assign a permission profile and, where supported, granular permissions independently of the position title.
5. Review and confirm the resulting access summary before saving.

Examples of official positions include Headteacher/Principal, Deputy Headteacher, Head of Academics, Head of Administration, Teacher, Subject Teacher, Finance Officer, Accounts Assistant, School Nurse, Librarian, ICT Officer, Records Officer, Guidance Counsellor, Laboratory Technician, and Administrative Assistant. The exact school-configurable catalogue remains to be finalized. Specialist titles are positions, not separate top-level account categories.

## 4. Local data protection

The application stores JSON data locally. The storage layer creates a pre-write backup and uses temporary-file replacement for an individual JSON file. This is not a complete backup and disaster-recovery system.

- Restrict access to the project and data directories using operating-system accounts and permissions.
- Keep the computer physically secure and patched.
- Do not place the repository or data directory in a publicly shared folder.
- Do not commit JSON records, backups, logs, diagnostic reports, or credentials.
- Establish an independently protected backup process appropriate to the school's risk and retention requirements.
- Periodically verify that backups can be read and restored in a disposable test environment.
- Use synthetic data for acceptance testing.

The application does not encrypt JSON files at rest and does not provide database transactions or inter-process locking.

## 5. Diagnostics and support

Local operational logs are written under the configured application-data directory and may include exception messages and tracebacks. Unexpected Python, thread, and Tkinter callback exceptions can generate a text report in the configured `issue_log` directory. The UI reports the saved path when it can. Neither logs nor reports are automatically uploaded or emailed.

Before sharing a report:
1. Open it locally.
2. Check for personal data, school details, file paths, exception messages, or secrets.
3. Remove or redact unnecessary sensitive content.
4. Share only the sanitized technical information through an approved channel.

Never send school JSON files, credentials, or encryption keys to Telix as a routine troubleshooting step.

## 6. Updates and change control

- Review release notes and the change history before updating.
- Back up the local data directory before any upgrade or migration.
- Test the update with a disposable copy first.
- Keep a record of the installed version and the date of update.
- Do not assume that a future architecture document describes functionality available in the current build.

## 7. Target school-local deployment — not implemented in this desktop build

The intended deployment model includes a school-local server, school-specific data isolation, school network/VPN configuration, authorized client devices, and configurable offline authorization. Deployment should establish the school's network and VPN defaults. Schools should be able to configure the permitted offline authorization period within supported policy limits.

Before that deployment is implemented, the following require approved engineering specifications and acceptance tests: network topology, VPN technology and key lifecycle, server hardening, device enrollment, authorization and revocation, offline expiry, synchronization conflict handling, encrypted backup keys, recovery, monitoring, and incident response.

Do not attempt to configure these target components using the current desktop application; the required services are not present.