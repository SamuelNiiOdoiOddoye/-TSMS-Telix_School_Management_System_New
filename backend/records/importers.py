"""Promotion adapters from approved legacy records into Django records."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from django.db import transaction

from records.models import Student, Subject, Teacher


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

    def _import(self, records: list[dict[str, Any]], model, required_fields: tuple[str, ...]) -> ImportOutcome:
        created = 0
        rejected: list[str] = []
        with transaction.atomic():
            for index, record in enumerate(records):
                external_id = str(record.get("external_id") or record.get("student_id") or record.get("teacher_id") or record.get("subject_id") or "").strip()
                if not external_id or any(not str(record.get(field, "")).strip() for field in required_fields):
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
