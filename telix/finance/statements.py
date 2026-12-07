"""Review-first bank/mobile-money statement candidate workflow."""

from __future__ import annotations

import csv
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any

from telix.core.errors import ValidationError
from telix.finance.ledger_service import FinanceLedgerService


class StatementImportService:
    def __init__(self, ledger: FinanceLedgerService) -> None:
        self._ledger = ledger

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
        return {**record, "statement_candidate_id": candidate["candidate_id"]}
