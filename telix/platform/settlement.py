"""Provider settlement reconciliation before finance posting."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from telix.platform.payments import PaymentEvent


@dataclass(frozen=True)
class SettlementMatch:
    event: PaymentEvent
    ledger_reference: str
    status: str


@dataclass(frozen=True)
class SettlementException:
    event: PaymentEvent
    reason: str


class SettlementReconciler:
    def reconcile(
        self, events: Iterable[PaymentEvent], ledger_references: set[str]
    ) -> tuple[list[SettlementMatch], list[SettlementException]]:
        matches: list[SettlementMatch] = []
        exceptions: list[SettlementException] = []
        seen: set[str] = set()
        for event in events:
            if event.provider_reference in seen:
                exceptions.append(SettlementException(event, "duplicate provider reference"))
            elif event.provider_reference in ledger_references:
                matches.append(SettlementMatch(event, event.provider_reference, "already_posted"))
            elif event.status != "paid":
                exceptions.append(SettlementException(event, "event is not paid"))
            else:
                matches.append(SettlementMatch(event, event.provider_reference, "ready_for_review"))
            seen.add(event.provider_reference)
        return matches, exceptions
