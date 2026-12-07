"""JSON-backed staff leave, benefits, and monthly payroll rules."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Any, Mapping

from telix.authentication.roles import SUPER_ADMIN, TEACHERS_READ, TEACHERS_WRITE, Authorization
from telix.core.errors import ValidationError
from telix.core.identifiers import generate_id
from telix.core.numbers import parse_amount
from telix.storage.json_store import JsonStore


class StaffHRService:
    def __init__(
        self,
        leave_store: JsonStore,
        entitlement_store: JsonStore,
        benefits_store: JsonStore,
        authorization: Authorization | None = None,
    ) -> None:
        self._leave = leave_store
        self._entitlements = entitlement_store
        self._benefits = benefits_store
        self._authorization = authorization or Authorization(SUPER_ADMIN)

    def list_leave(self, teacher_id: str = "") -> list[dict[str, Any]]:
        self._authorization.require(TEACHERS_READ)
        return [
            row
            for row in self._leave.load()
            if not teacher_id
            or row.get("teacher_id", "").casefold() == teacher_id.strip().casefold()
        ]

    def leave_balances(self, teacher_id: str = "") -> list[dict[str, Any]]:
        self._authorization.require(TEACHERS_READ)
        balances = []
        for row in self._entitlements.load():
            if teacher_id and row.get("teacher_id", "").casefold() != teacher_id.strip().casefold():
                continue
            total = int(row.get("annual_days", 0)) + int(row.get("carried_days", 0))
            used = int(row.get("used_days", 0))
            balances.append({**row, "available_days": total - used})
        return balances

    def set_entitlement(self, values: Mapping[str, object]) -> dict[str, Any]:
        self._authorization.require(TEACHERS_WRITE)
        teacher_id = str(values.get("teacher_id", "")).strip().upper()
        leave_type = str(values.get("leave_type", "")).strip().title()
        annual_days = self._positive_int(values.get("annual_days"), "Annual days")
        carried_days = self._nonnegative_int(values.get("carried_days", 0), "Carried days")
        if not teacher_id or not leave_type:
            raise ValidationError("Teacher ID and leave type are required.")
        records = self._entitlements.load()
        existing = next(
            (
                row
                for row in records
                if row.get("teacher_id") == teacher_id and row.get("leave_type") == leave_type
            ),
            None,
        )
        result = existing or {
            "entitlement_id": generate_id("ENT"),
            "teacher_id": teacher_id,
            "leave_type": leave_type,
            "used_days": 0,
        }
        result.update({"annual_days": annual_days, "carried_days": carried_days})
        if existing is None:
            records.append(result)
        self._entitlements.save(records)
        return result

    def request_leave(self, values: Mapping[str, object]) -> dict[str, Any]:
        self._authorization.require(TEACHERS_WRITE)
        teacher_id = str(values.get("teacher_id", "")).strip().upper()
        leave_type = str(values.get("leave_type", "")).strip().title()
        starts_on, ends_on = self._date_range(values.get("starts_on"), values.get("ends_on"))
        reason = str(values.get("reason", "")).strip()
        entitlement = next(
            (
                row
                for row in self._entitlements.load()
                if row.get("teacher_id") == teacher_id and row.get("leave_type") == leave_type
            ),
            None,
        )
        days = (ends_on - starts_on).days + 1
        available = (
            int(entitlement.get("annual_days", 0))
            + int(entitlement.get("carried_days", 0))
            - int(entitlement.get("used_days", 0))
            if entitlement
            else 0
        )
        if not teacher_id or not leave_type or not reason or entitlement is None:
            raise ValidationError("Teacher, leave type, entitlement, and reason are required.")
        if days > available:
            raise ValidationError(
                f"Leave request exceeds the available entitlement ({available} days)."
            )
        result = {
            "leave_id": generate_id("LEAVE"),
            "teacher_id": teacher_id,
            "leave_type": leave_type,
            "starts_on": starts_on.isoformat(),
            "ends_on": ends_on.isoformat(),
            "days": days,
            "reason": reason,
            "status": "pending",
            "approved_by": "",
        }
        self._leave.save([*self._leave.load(), result])
        return result

    def decide_leave(self, leave_id: str, status: str, approver: str) -> dict[str, Any]:
        self._authorization.require(TEACHERS_WRITE)
        if status not in {"approved", "rejected"} or not approver.strip():
            raise ValidationError("Leave decision and approver are required.")
        records = self._leave.load()
        row = next((item for item in records if item.get("leave_id") == leave_id), None)
        if row is None or row.get("status") != "pending":
            raise ValidationError("Only pending leave requests can be decided.")
        if status == "approved":
            entitlement = next(
                (
                    item
                    for item in self._entitlements.load()
                    if item.get("teacher_id") == row["teacher_id"]
                    and item.get("leave_type") == row["leave_type"]
                ),
                None,
            )
            if entitlement is None:
                raise ValidationError("Leave entitlement no longer exists.")
            entitlement["used_days"] = int(entitlement.get("used_days", 0)) + int(row["days"])
            entitlements = self._entitlements.load()
            entitlements = [
                entitlement
                if item.get("entitlement_id") == entitlement.get("entitlement_id")
                else item
                for item in entitlements
            ]
            self._entitlements.save(entitlements)
        row.update({"status": status, "approved_by": approver.strip()})
        self._leave.save(records)
        return row

    def list_benefits(self, teacher_id: str = "") -> list[dict[str, Any]]:
        self._authorization.require(TEACHERS_READ)
        return [
            row
            for row in self._benefits.load()
            if not teacher_id
            or row.get("teacher_id", "").casefold() == teacher_id.strip().casefold()
        ]

    def benefits_report(self, teacher_id: str = "") -> dict[str, Any]:
        rows = self.list_benefits(teacher_id)
        active = [row for row in rows if row.get("eligible") and row.get("status") == "active"]
        return {
            "teacher_id": teacher_id.strip().upper(),
            "benefits": rows,
            "active_count": len(active),
            "employee_total": sum(
                (self._amount(row.get("employee_amount", 0), "Benefit") for row in active),
                Decimal("0"),
            ),
            "employer_total": sum(
                (self._amount(row.get("employer_amount", 0), "Benefit") for row in active),
                Decimal("0"),
            ),
        }

    def set_benefit(self, values: Mapping[str, object]) -> dict[str, Any]:
        self._authorization.require(TEACHERS_WRITE)
        teacher_id = str(values.get("teacher_id", "")).strip().upper()
        name = str(values.get("name", "")).strip()
        employee_amount = self._amount(values.get("employee_amount", 0), "Employee contribution")
        employer_amount = self._amount(values.get("employer_amount", 0), "Employer contribution")
        if not teacher_id or not name:
            raise ValidationError("Teacher ID and benefit name are required.")
        result = {
            "benefit_id": generate_id("BEN"),
            "teacher_id": teacher_id,
            "name": name,
            "employee_amount": str(employee_amount),
            "employer_amount": str(employer_amount),
            "eligible": str(values.get("eligible", "yes")).casefold() in {"yes", "true", "1"},
            "status": "active",
        }
        self._benefits.save([*self._benefits.load(), result])
        return result

    def calculate_payroll(
        self, teacher_id: str, month: str, teachers: list[dict[str, Any]]
    ) -> dict[str, Any]:
        self._authorization.require(TEACHERS_READ)
        try:
            period = date.fromisoformat(f"{month}-01")
        except ValueError as error:
            raise ValidationError("Payroll month must use YYYY-MM format.") from error
        teacher = next(
            (
                row
                for row in teachers
                if str(row.get("teacher_id", "")).casefold() == teacher_id.strip().casefold()
            ),
            None,
        )
        if teacher is None:
            raise ValidationError("Teacher record was not found.")
        gross = self._amount(teacher.get("salary", 0), "Salary")
        benefits = [
            row
            for row in self.list_benefits(teacher_id)
            if row.get("eligible") and row.get("status") == "active"
        ]
        employee_deductions = sum(
            (self._amount(row.get("employee_amount", 0), "Benefit") for row in benefits),
            Decimal("0"),
        )
        employer_contributions = sum(
            (self._amount(row.get("employer_amount", 0), "Benefit") for row in benefits),
            Decimal("0"),
        )
        return {
            "teacher_id": teacher_id.strip().upper(),
            "month": period.strftime("%Y-%m"),
            "gross_salary": gross,
            "employee_benefits": employee_deductions,
            "employer_benefits": employer_contributions,
            "net_pay": gross - employee_deductions,
            "total_employer_cost": gross + employer_contributions,
        }

    @staticmethod
    def _date_range(start: object, end: object) -> tuple[date, date]:
        try:
            starts_on, ends_on = (
                date.fromisoformat(str(start).strip()),
                date.fromisoformat(str(end).strip()),
            )
        except ValueError as error:
            raise ValidationError("Leave dates must use YYYY-MM-DD.") from error
        if ends_on < starts_on:
            raise ValidationError("Leave end date must not precede its start date.")
        return starts_on, ends_on

    @staticmethod
    def _amount(value: object, label: str) -> Decimal:
        amount = parse_amount(value)
        if amount is None or amount < 0:
            raise ValidationError(f"{label} must be a non-negative amount.")
        return amount

    @staticmethod
    def _positive_int(value: object, label: str) -> int:
        result = StaffHRService._nonnegative_int(value, label)
        if result <= 0:
            raise ValidationError(f"{label} must be positive.")
        return result

    @staticmethod
    def _nonnegative_int(value: object, label: str) -> int:
        try:
            result = int(str(value).strip())
        except (TypeError, ValueError) as error:
            raise ValidationError(f"{label} must be a whole number.") from error
        if result < 0:
            raise ValidationError(f"{label} must not be negative.")
        return result
