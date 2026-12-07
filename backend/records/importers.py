"""Promotion adapters from approved legacy records into Django records."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any

from django.db import transaction

from records.models import Attendance, Enrollment, Payment, Student, Subject, Teacher


@dataclass(frozen=True)
class ImportOutcome:
    created: int
    rejected: tuple[str, ...]


class ApprovedRecordImporter:
    """Import only records explicitly supplied by an approval workflow."""

    def __init__(self, school_id):
        self.school_id = school_id

    def students(self, records: list[dict[str, Any]]) -> ImportOutcome:
        return self._import(records, Student, ("first_name", "last_name"))

    def teachers(self, records: list[dict[str, Any]]) -> ImportOutcome:
        return self._import(records, Teacher, ("first_name", "last_name"))

    def subjects(self, records: list[dict[str, Any]]) -> ImportOutcome:
        return self._import(records, Subject, ("name",))

    def enrollments(self, records: list[dict[str, Any]]) -> ImportOutcome:
        created = 0
        rejected: list[str] = []
        with transaction.atomic():
            for index, record in enumerate(records):
                external_id = self._external_id(record, "enrollment_id")
                student = self._related(record, Student, "student_id")
                starts_on = self._date(record.get("starts_on"))
                if (
                    not external_id
                    or student is None
                    or starts_on is None
                    or not str(record.get("class_name", "")).strip()
                ):
                    rejected.append(f"row {index + 1}: missing or invalid enrollment fields")
                    continue
                if self._duplicate(Enrollment, external_id):
                    rejected.append(f"row {index + 1}: duplicate external_id")
                    continue
                Enrollment.objects.create(
                    school_id=self.school_id,
                    external_id=external_id,
                    student=student,
                    class_name=str(record["class_name"]).strip(),
                    starts_on=starts_on,
                    ends_on=self._date(record.get("ends_on")),
                )
                created += 1
        return ImportOutcome(created, tuple(rejected))

    def payments(self, records: list[dict[str, Any]]) -> ImportOutcome:
        created = 0
        rejected: list[str] = []
        with transaction.atomic():
            for index, record in enumerate(records):
                external_id = self._external_id(record, "payment_id")
                student = self._related(record, Student, "student_id")
                payment_date = self._date(record.get("payment_date"))
                amount = self._amount(record.get("amount"))
                if not external_id or student is None or payment_date is None or amount is None:
                    rejected.append(f"row {index + 1}: missing or invalid payment fields")
                    continue
                if self._duplicate(Payment, external_id):
                    rejected.append(f"row {index + 1}: duplicate external_id")
                    continue
                Payment.objects.create(
                    school_id=self.school_id,
                    external_id=external_id,
                    student=student,
                    payment_date=payment_date,
                    amount=amount,
                    reference=str(record.get("reference", "")).strip(),
                )
                created += 1
        return ImportOutcome(created, tuple(rejected))

    def attendance(self, records: list[dict[str, Any]]) -> ImportOutcome:
        created = 0
        rejected: list[str] = []
        with transaction.atomic():
            for index, record in enumerate(records):
                external_id = self._external_id(record, "attendance_id")
                student = self._related(record, Student, "student_id")
                subject = self._related(record, Subject, "subject_id", required=False)
                attendance_date = self._date(record.get("attendance_date"))
                status = str(record.get("status", "")).strip()
                if not external_id or student is None or attendance_date is None or not status:
                    rejected.append(f"row {index + 1}: missing or invalid attendance fields")
                    continue
                if self._duplicate(Attendance, external_id):
                    rejected.append(f"row {index + 1}: duplicate external_id")
                    continue
                Attendance.objects.create(
                    school_id=self.school_id,
                    external_id=external_id,
                    student=student,
                    subject=subject,
                    attendance_date=attendance_date,
                    session_id=str(record.get("session_id", "")).strip(),
                    status=status,
                )
                created += 1
        return ImportOutcome(created, tuple(rejected))

    def _external_id(self, record: dict[str, Any], alias: str) -> str:
        return str(record.get("external_id") or record.get(alias) or "").strip()

    def _duplicate(self, model, external_id: str) -> bool:
        return model.objects.filter(school_id=self.school_id, external_id=external_id).exists()

    def _related(self, record: dict[str, Any], model, field: str, required: bool = True):
        value = str(record.get(field, "")).strip()
        if not value:
            return None
        result = model.objects.filter(school_id=self.school_id, external_id=value).first()
        return result if result is not None or required else None

    @staticmethod
    def _date(value: Any) -> date | None:
        try:
            return date.fromisoformat(str(value).strip()) if value else None
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _amount(value: Any) -> Decimal | None:
        try:
            amount = Decimal(str(value))
        except (InvalidOperation, TypeError, ValueError):
            return None
        return amount if amount > 0 else None

    def _import(
        self, records: list[dict[str, Any]], model, required_fields: tuple[str, ...]
    ) -> ImportOutcome:
        created = 0
        rejected: list[str] = []
        with transaction.atomic():
            for index, record in enumerate(records):
                external_id = str(
                    record.get("external_id")
                    or record.get("student_id")
                    or record.get("teacher_id")
                    or record.get("subject_id")
                    or ""
                ).strip()
                if not external_id or any(
                    not str(record.get(field, "")).strip() for field in required_fields
                ):
                    rejected.append(f"row {index + 1}: missing required fields")
                    continue
                if model.objects.filter(school_id=self.school_id, external_id=external_id).exists():
                    rejected.append(f"row {index + 1}: duplicate external_id")
                    continue
                values = {field: str(record[field]).strip() for field in required_fields}
                values["external_id"] = external_id
                if model is Student:
                    values["status"] = str(record.get("status", "active")).strip() or "active"
                model.objects.create(school_id=self.school_id, **values)
                created += 1
        return ImportOutcome(created, tuple(rejected))
