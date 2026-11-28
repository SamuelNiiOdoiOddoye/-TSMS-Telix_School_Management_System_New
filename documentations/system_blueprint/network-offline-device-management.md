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

## 2A. Connectivity states and local re-authorization

The target design distinguishes two different outages:

### Internet unavailable, school LAN available

If the laptop can still reach the school's local server over the school LAN, it validates its device authorization against that server. Loss of internet access alone must not trigger an emergency extension, because the school-local authority remains reachable. Essential school workflows should continue according to the school's local availability policy.

### Laptop isolated from the school server as well

If the laptop cannot reach the school-local server (for example, it is temporarily away from the school network or the local server/network is unavailable), it may continue only within its previously issued, device-bound offline authorization. When that authorization expires, the platform should provide a controlled **local emergency re-authorization** route for genuine connectivity-isolation cases.

The recommended emergency mechanism is provisioned during deployment and should be cryptographically signed, device-bound, time-limited, replay-protected, and auditable. It must identify the authorizing administrator, affected device, issue time, reason, permitted scope, and new expiry. Sensitive operations should support an additional approval requirement, configurable by the school—for example, approval by a second authorized administrator. The exact default extension duration, maximum repeated uses, and approval policy are deployment-configurable values, not hard-coded universal constants. The mechanism must not become an unlimited offline bypass.

When the device reconnects to the school server, it must validate the authorization, submit its emergency re-authorization record and relevant audit events, and reconcile any queued changes under the approved synchronization rules. A local extension cannot prevent the school from revoking the device once the authorization service can reach it; while the device remains isolated, the bounded expiry remains an unavoidable enforcement limit and must be explained in the threat model.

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