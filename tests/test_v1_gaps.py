import csv

import pytest

from telix.attendance.subject_service import SubjectAttendanceService
from telix.core.errors import ValidationError
from telix.finance.repository import FinanceRepository
from telix.finance.ledger_service import FinanceLedgerService
from telix.finance.statements import StatementImportService
from telix.storage.json_store import JsonStore


def test_subject_attendance_uses_session_duplicate_key(tmp_path):
    service = SubjectAttendanceService(
        JsonStore(tmp_path / "subject.json"), lambda value: value == "STU-1"
    )
    values = {
        "student_id": "STU-1",
        "subject_id": "MATH",
        "session_id": "MATH-1",
        "attendance_date": "2026-12-07",
        "status": "Present",
    }
    service.add(values)
    with pytest.raises(ValidationError):
        service.add(values)


def test_statement_extraction_requires_review_before_posting(tmp_path):
    statement = tmp_path / "statement.csv"
    with statement.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["reference", "date", "amount", "description"])
        writer.writeheader()
        writer.writerow(
            {"reference": "TX-1", "date": "2026-12-07", "amount": "25.00", "description": "Fees"}
        )
    repository = FinanceRepository(
        {
            "payment": JsonStore(tmp_path / "payments.json"),
            "expense": JsonStore(tmp_path / "expenses.json"),
        }
    )
    ledger = FinanceLedgerService(repository, lambda value: value == "STU-1")
    service = StatementImportService(ledger)
    candidate = service.extract_csv(statement)[0]
    assert candidate["status"] == "pending_review"
    approved = service.approve(candidate, "STU-1")
    assert approved["statement_candidate_id"] == "TX-1"


def test_statement_candidates_survive_restart_and_can_be_rejected(tmp_path):
    store = JsonStore(tmp_path / "candidates.json")
    repository = FinanceRepository(
        {
            "payment": JsonStore(tmp_path / "payments.json"),
            "expense": JsonStore(tmp_path / "expenses.json"),
        }
    )
    ledger = FinanceLedgerService(repository, lambda value: value == "STU-1")
    service = StatementImportService(ledger, store)
    statement = tmp_path / "statement.csv"
    statement.write_text("reference,date,amount\nTX-2,2026-12-07,10.00\n", encoding="utf-8")
    service.import_csv(statement)
    restarted = StatementImportService(ledger, store)
    assert [row["candidate_id"] for row in restarted.pending()] == ["TX-2"]
    restarted.reject("TX-2")
    assert restarted.pending() == []
