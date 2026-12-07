"""Server-side hash-chained audit events."""

from __future__ import annotations

import hashlib
import json

from django.db import transaction

from records.models import AuditEvent


class AuditEventService:
    def append(self, school_id, actor_id: str, action: str, details: dict) -> AuditEvent:
        with transaction.atomic():
            previous = (
                AuditEvent.objects.filter(school_id=school_id)
                .order_by("-occurred_at", "-id")
                .first()
            )
            previous_hash = previous.event_hash if previous else "GENESIS"
            canonical = json.dumps(
                {
                    "school_id": str(school_id),
                    "actor_id": actor_id,
                    "action": action,
                    "details": details,
                    "previous_hash": previous_hash,
                },
                sort_keys=True,
                separators=(",", ":"),
            )
            event_hash = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
            return AuditEvent.objects.create(
                school_id=school_id,
                actor_id=actor_id,
                action=action,
                details=details,
                previous_hash=previous_hash,
                event_hash=event_hash,
            )

    def verify(self, school_id) -> bool:
        previous_hash = "GENESIS"
        events = AuditEvent.objects.filter(school_id=school_id).order_by("occurred_at", "id")
        for event in events:
            canonical = json.dumps(
                {
                    "school_id": str(school_id),
                    "actor_id": event.actor_id,
                    "action": event.action,
                    "details": event.details,
                    "previous_hash": previous_hash,
                },
                sort_keys=True,
                separators=(",", ":"),
            )
            if (
                event.previous_hash != previous_hash
                or event.event_hash != hashlib.sha256(canonical.encode("utf-8")).hexdigest()
            ):
                return False
            previous_hash = event.event_hash
        return True
