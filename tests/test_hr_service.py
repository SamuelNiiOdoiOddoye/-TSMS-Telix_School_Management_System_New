from decimal import Decimal

import pytest

from telix.authentication.roles import Authorization, SUPER_ADMIN
from telix.core.errors import ValidationError
from telix.hr.service import StaffHRService
from telix.storage.json_store import JsonStore


def service(tmp_path):
    return StaffHRService(
        JsonStore(tmp_path / "leave.json"),
        JsonStore(tmp_path / "entitlements.json"),
        JsonStore(tmp_path / "benefits.json"),
        Authorization(SUPER_ADMIN),
    )


def test_leave_entitlement_request_and_approval_consumes_balance(tmp_path):
    hr = service(tmp_path)
    hr.set_entitlement(
        {"teacher_id": "T-1", "leave_type": "Annual", "annual_days": "10", "carried_days": "2"}
    )
    request = hr.request_leave(
        {
            "teacher_id": "T-1",
            "leave_type": "Annual",
            "starts_on": "2026-01-05",
            "ends_on": "2026-01-06",
            "reason": "Rest",
        }
    )
    assert request["status"] == "pending"
    assert hr.decide_leave(request["leave_id"], "approved", SUPER_ADMIN)["status"] == "approved"
    assert hr._entitlements.load()[0]["used_days"] == 2
    assert hr.leave_balances("T-1")[0]["available_days"] == 10


def test_leave_cannot_exceed_available_entitlement(tmp_path):
    hr = service(tmp_path)
    hr.set_entitlement(
        {"teacher_id": "T-1", "leave_type": "Sick", "annual_days": "1", "carried_days": "0"}
    )
    with pytest.raises(ValidationError, match="exceeds"):
        hr.request_leave(
            {
                "teacher_id": "T-1",
                "leave_type": "Sick",
                "starts_on": "2026-01-05",
                "ends_on": "2026-01-07",
                "reason": "Illness",
            }
        )


def test_benefits_are_included_in_net_pay_and_employer_cost(tmp_path):
    hr = service(tmp_path)
    hr.set_benefit(
        {"teacher_id": "T-1", "name": "Health", "employee_amount": "50", "employer_amount": "100"}
    )
    payroll = hr.calculate_payroll("T-1", "2026-01", [{"teacher_id": "T-1", "salary": "3000"}])
    assert payroll["gross_salary"] == Decimal("3000")
    assert payroll["net_pay"] == Decimal("2950")
    assert payroll["total_employer_cost"] == Decimal("3100")
    report = hr.benefits_report("T-1")
    assert report["active_count"] == 1
    assert report["employer_total"] == Decimal("100")
