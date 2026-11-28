# Network, VPN, Offline Operation, and Device Management

## Status

Target architecture specification. The current desktop application does not configure or use a school VPN, central school server, device authorization service, or multi-device offline mode.

## 1. School network and VPN

The school network and VPN are intended to be configured as part of deployment. Authorized devices should use the approved school network path to reach their school's local environment. The VPN is the default secure access path for approved remote or segmented connectivity; exact protocol, routing, identity, certificate, and key-management choices remain to be finalized by engineering.

Network policy must isolate school services from untrusted networks, restrict access to required service ports, separate administration paths from ordinary user access, avoid exposing school databases directly to the public internet, provide monitoring, and support credential/certificate revocation and rotation.

## 2. Offline operation

The school should continue essential local operations when internet connectivity is unavailable, provided the school-local service and network remain available. Authorized laptops or clients may continue a bounded offline mode when disconnected from the school environment.

Offline authorization requirements:

- The school can configure the maximum offline authorization period within supported limits.
- Deployment establishes a secure default policy.
- Authorization is tied to school, device, and permitted user/workflow scope.
- Expiry is enforced locally and cannot be extended merely by changing the client clock.
- The client clearly communicates offline status and remaining authorization where appropriate.
- Once expired, protected operations fail closed; the exact read-only or restricted-access fallback must be specified per workflow.
- Reconnection validates authorization and submits queued changes only after integrity and conflict checks.

Offline mode must not be interpreted as unrestricted access to a full copy of every school record.

## 3. Device lifecycle

The target platform should support device registration, school assignment, identity verification, secure credential provisioning, school approval, policy assignment, status tracking, suspension, revocation, replacement, recovery, and secure decommissioning.

A revoked device must not obtain new authorization. If it was offline at revocation time, enforcement occurs when it reconnects or when its bounded offline authorization expires. This limitation must be explicit in the threat model.

## 4. Replacement and emergency continuity

When a device is replaced, verify the school and requester; register a new device identity; authorize only the data and workflows required; restore from an approved school-bound backup or synchronize from the authoritative school server; verify integrity and school identity; revoke the old device; and confirm that the old device cannot regain access after reconnection or expiry.

Do not clone device credentials or treat a replacement device as the same cryptographic identity.

## 5. Synchronization

Before offline writes are released, define a synchronization protocol covering idempotency, record versions, conflict detection, duplicate submission, retries, partial failure, deletion/tombstones, audit continuity, and user-visible conflict resolution. Financial and attendance records require especially explicit conflict rules. No automatic last-write-wins assumption should be made for sensitive records.

## 6. Acceptance scenarios

- School network works while internet access is unavailable.
- Authorized device can operate only within its assigned school scope.
- Offline authorization expires at the configured limit.
- A revoked device is denied after reconnection and cannot renew.
- Replacement device is authorized without cloning old credentials.
- Duplicate or conflicting offline updates are detected and handled according to policy.
- A device belonging to one school cannot access another school's environment.