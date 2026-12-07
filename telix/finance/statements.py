"""Review-first bank/mobile-money statement candidate workflow."""

from __future__ import annotations

import csv
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any

from telix.core.errors import ValidationError
from telix.finance.ledger_service import FinanceLedgerService
from telix.storage.json_store import JsonStore


class StatementImportService:
    def __init__(
        self, ledger: FinanceLedgerService, candidate_store: JsonStore | None = None
    ) -> None:
        self._ledger = ledger
        self._candidate_store = candidate_store

    def extract_csv(self, path: Path) -> list[dict[str, Any]]:
        candidates: list[dict[str, Any]] = []
        with path.open("r", encoding="utf-8-sig", newline="") as source:
            for row_number, row in enumerate(csv.DictReader(source), start=2):
                reference = (row.get("reference") or row.get("transaction_id") or "").strip()
                raw_date = (row.get("date") or row.get("payment_date") or "").strip()
                raw_amount = (row.get("amount") or "").strip()
                if not reference or not raw_date or not raw_amount:
                    raise ValidationError(
                        f"Statement row {row_number} is missing reference, date, or amount."
                    )
                try:
                    parsed_date = date.fromisoformat(raw_date)
                    amount = Decimal(raw_amount)
                except (ValueError, ArithmeticError) as error:
                    raise ValidationError(
                        f"Statement row {row_number} has invalid date or amount."
                    ) from error
                if parsed_date.isoformat() != raw_date or amount <= 0:
                    raise ValidationError(f"Statement row {row_number} has invalid date or amount.")
                candidates.append(
                    {
                        "candidate_id": reference,
                        "payment_date": raw_date,
                        "amount": amount,
                        "description": (row.get("description") or "").strip(),
                        "status": "pending_review",
                    }
                )
        return candidates

    def import_csv(self, path: Path) -> list[dict[str, Any]]:
        """Extract and persist pending candidates so reviews survive restart."""
        candidates = self.extract_csv(path)
        if self._candidate_store is None:
            return candidates
        existing = {str(row.get("candidate_id")): row for row in self._candidate_store.load()}
        for candidate in candidates:
            existing.setdefault(str(candidate["candidate_id"]), candidate)
        self._candidate_store.save(list(existing.values()))
        return [row for row in existing.values() if row.get("status") == "pending_review"]

    def pending(self) -> list[dict[str, Any]]:
        if self._candidate_store is None:
            return []
        return [
            row for row in self._candidate_store.load() if row.get("status") == "pending_review"
        ]

    def approve(self, candidate: dict[str, Any], student_id: str) -> dict[str, Any]:
        if candidate.get("status") != "pending_review":
            raise ValidationError("Only pending statement candidates can be approved.")
        record = self._ledger.add_payment(
            {
                "student_id": student_id,
                "payment_date": candidate["payment_date"],
                "amount": candidate["amount"],
                "description": candidate.get("description", ""),
            }
        )
        if self._candidate_store is not None:
            records = self._candidate_store.load()
            for stored in records:
                if stored.get("candidate_id") == candidate.get("candidate_id"):
                    stored.update({"status": "approved", "student_id": student_id})
                    break
            self._candidate_store.save(records)
        return {**record, "statement_candidate_id": candidate["candidate_id"]}

    def reject(self, candidate_id: str) -> None:
        if self._candidate_store is None:
            raise ValidationError("Statement candidate persistence is not configured.")
        records = self._candidate_store.load()
        for candidate in records:
            if candidate.get("candidate_id") == candidate_id:
                if candidate.get("status") != "pending_review":
                    raise ValidationError("Only pending statement candidates can be rejected.")
                candidate["status"] = "rejected"
                self._candidate_store.save(records)
                return
        raise ValidationError("Statement candidate was not found.")
