# Backup, Restoration, and Disaster Recovery

## Status

This document defines the target direction. The current desktop application creates per-file JSON backups before writes, but it does not implement the complete encrypted school backup, Telix submission, or device recovery architecture described here.

## 1. Objectives

Backups must protect school data against accidental deletion, device failure, corruption, ransomware, and deployment failure. Restoration must preserve school isolation, data integrity, authorization, and auditability.

## 2. Backup principles

- Backups are school-specific and must never be mixed across schools.
- Backup data must be encrypted before it leaves the protected school environment.
- Encryption keys must be managed separately from the backup payload.
- Access to create, export, submit, inspect metadata, and restore backups must be permission-controlled and auditable.
- Backup retention and deletion periods must be configurable under an approved policy.
- Backup jobs must report success or failure and provide verifiable metadata.
- A backup is not considered reliable until restoration has been tested.

## 3. Backup locations and Telix support

The intended design includes protected local encrypted backups at the school. A school may optionally submit an encrypted backup artifact to Telix through an explicitly authorized process. Telix may support storage, integrity verification, licensing association, or recovery coordination, but must not gain unrestricted access to plaintext school records by default.

Local Telix technician administration may be available only through a controlled, authorized, school-approved process. The current desktop application does not include remote control of school computers. The future support model must define the exact boundary between platform administration and school data access.

## 4. Restore workflow

1. Verify school identity and the authority of the requester.
2. Identify the backup, creation time, schema/version, integrity metadata, and school binding.
3. Verify that the required decryption key is available through the approved key-custody process.
4. Select an isolated restoration target.
5. Restore without overwriting the only surviving copy.
6. Run integrity and consistency checks.
7. Validate critical workflows and record counts with the school.
8. Record actor, approval, backup identifier, target, result, and time.
9. Re-authorize devices and revoke compromised or replaced devices as required.

## 5. Device replacement

A replacement device should be provisioned with a new device identity. It may receive authorized data from the school server or an approved encrypted backup. The old device must be revoked through the device lifecycle process. Recovery must not copy old device secrets to the replacement.

## 6. Recovery testing

Test backup readability, decryption, restore time, data consistency, school isolation, role permissions after restore, and device reauthorization. Conduct periodic recovery drills and retain evidence of the results.

## 7. Decisions still required

Specify encryption algorithms and key hierarchy, key escrow/recovery model, backup frequency, retention, geographic storage constraints, integrity format, incremental versus full backups, restore-point objectives, recovery-time objectives, and the approval workflow for Telix-assisted recovery. These are not safely inferred from a high-level product brief.