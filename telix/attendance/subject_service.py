"""Subject/session attendance with explicit duplicate protection."""

from __future__ import annotations

from datetime import date
from typing import Any, Callable, Mapping

from telix.attendance.rules import ATTENDANCE_STATUSES
from telix.authentication.roles import ATTENDANCE_READ, ATTENDANCE_WRITE, Authorization, SUPER_ADMIN
from telix.core.errors import ValidationError
from telix.core.identifiers import generate_id
from telix.storage.json_store import JsonStore


class SubjectAttendanceService:
    def __init__(
        self,
        store: JsonStore,
        student_exists: Callable[[str], bool],
        authorization: Authorization | None = None,
    ) -> None:
        self._store = store
        self._student_exists = student_exists
        self._authorization = authorization or Authorization(SUPER_ADMIN)

    def list(
        self, *, student_id: str = "", attendance_date: str = "", subject_id: str = ""
    ) -> list[dict[str, Any]]:
        self._authorization.require(ATTENDANCE_READ)
        return [
            row
            for row in self._store.load()
            if (
                not student_id
                or row.get("student_id", "").casefold() == student_id.strip().casefold()
            )
            and (not attendance_date or row.get("attendance_date") == attendance_date)
            and (
                not subject_id
                or row.get("subject_id", "").casefold() == subject_id.strip().casefold()
            )
        ]

    def add(self, values: Mapping[str, object]) -> dict[str, Any]:
        self._authorization.require(ATTENDANCE_WRITE)
        student_id = str(values.get("student_id", "")).strip().upper()
        subject_id = str(values.get("subject_id", "")).strip().upper()
        session_id = str(values.get("session_id", "")).strip().upper()
        attendance_date = str(values.get("attendance_date", "")).strip()
        status = str(values.get("status", "")).strip().title()
        if not student_id or not self._student_exists(student_id):
            raise ValidationError("Select an existing student for subject attendance.")
        if not subject_id or not session_id:
            raise ValidationError("Subject and session IDs are required.")
        try:
            parsed_date = date.fromisoformat(attendance_date)
        except ValueError as error:
            raise ValidationError("Attendance date must use the format YYYY-MM-DD.") from error
        if parsed_date.isoformat() != attendance_date or status not in ATTENDANCE_STATUSES:
            raise ValidationError("Subject attendance date or status is invalid.")
        records = self._store.load()
        if any(
            row.get("student_id") == student_id
            and row.get("subject_id") == subject_id
            and row.get("session_id") == session_id
            and row.get("attendance_date") == attendance_date
            for row in records
        ):
            raise ValidationError(
                "Subject attendance already exists for this student/session/date."
            )
        record = {
            "attendance_id": generate_id("SATT"),
            "student_id": student_id,
            "subject_id": subject_id,
            "session_id": session_id,
            "attendance_date": attendance_date,
            "status": status,
        }
        self._store.save([*records, record])
        return record
