# Telix Administration and Support Guide

## 1. Scope and authority

This guide defines support principles for the current desktop product and target operating procedures for the future school-local platform. It does not grant Telix personnel access to school devices or records.

Telix central services are intended to support licensing, authorized platform administration, device authorization coordination, support workflow, and recovery coordination. They must not provide unrestricted remote control of school computers.

## 2. Current desktop support

For an issue report, collect only what is necessary:

- TSMS version and source revision, if known.
- Operating system and Python version.
- Time of failure and reproducible steps.
- Expected and actual behaviour.
- Relevant sanitized traceback or diagnostic report.

Ask the school's authorized contact to review and sanitize local reports before sharing. Do not request passwords, student records, school JSON files, or full data backups for routine troubleshooting.

Classify reports as installation, authentication, data validation, storage, UI, reporting, performance, or suspected security incident. Record severity, affected version, reproduction status, and agreed next action.

## 3. Access boundaries

- School administrators manage school-level users and operational data.
- Telix personnel should receive only the minimum platform privileges needed for an explicitly authorized task.
- Support access must be attributable, scoped, time-limited where practical, and recorded.
- A support ticket does not itself authorize access to school data or devices.
- Remote-control access is not an assumed or default capability.
- Any future emergency access process must define school approval, scope, duration, evidence, notification, and revocation.

## 4. Target device lifecycle — not implemented

The target platform is expected to support device registration, authorization, status tracking, revocation, and replacement. A future support workflow should:

1. Verify the requesting school and the authority of the requester.
2. Verify the device identity and reason for the requested action.
3. Obtain the school's required approval.
4. Issue a new device authorization under the school's policy.
5. Restore only the school data and configuration that the replacement device is authorized to receive.
6. Revoke the old device when appropriate and record the revocation.
7. Confirm that revocation is enforced when the old device reconnects and that offline expiry behaviour is defined.
8. Record the action, actor, approval, timestamps, device identifiers, and outcome.

This is a design workflow, not an executable feature of the current desktop build.

## 5. Backup and recovery boundary

School data backups are intended to remain encrypted and under controlled school-specific access. Telix may support an authorized backup submission or recovery coordination process, but must not obtain unrestricted access to the contents by default. See [Backup and Recovery](../system_blueprint/backup-recovery.md).

Recovery should verify school identity, backup provenance, authorization, key availability, target device, and restoration outcome. A recovery action must not merge data across schools.

## 6. Incident handling

For suspected data exposure, unauthorized access, lost device, or compromised credentials:

- Preserve relevant technical evidence without copying unnecessary school records.
- Notify the school's designated administrator through the approved channel.
- Escalate suspected platform compromise to the designated security owner.
- Restrict or revoke affected credentials/devices when an authorized mechanism exists.
- Record decisions and actions.
- Do not claim a device has been remotely wiped or revoked unless the platform reports successful enforcement.

## 7. Operational readiness

Before the target control plane or device workflows are released, define and test identity verification, role separation, approval records, audit events, revocation propagation, key custody, recovery drills, service availability, and incident escalation. These controls are release prerequisites, not optional documentation tasks.