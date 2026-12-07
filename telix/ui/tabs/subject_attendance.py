"""Desktop subject/session attendance workflow."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from telix.attendance.rules import ATTENDANCE_STATUSES
from telix.ui.tabs.base import BaseTab, TabContext
from telix.ui.widgets.forms import add_button_row, add_form_field
from telix.ui.widgets.tables import create_tree, replace_rows


class SubjectAttendanceTab(BaseTab):
    key = "subject_attendance"
    title = "Subject Attendance"

    def __init__(self, notebook: ttk.Notebook, context: TabContext) -> None:
        super().__init__(notebook, context)
        self.fields = {
            key: tk.StringVar()
            for key in ("student_id", "subject_id", "session_id", "attendance_date")
        }
        self.fields["status"] = tk.StringVar(value=ATTENDANCE_STATUSES[0])
        self._build()

    def _build(self) -> None:
        form = ttk.LabelFrame(self.frame, text="Record subject/session attendance", padding=10)
        form.pack(fill="x")
        add_form_field(form, "Student ID", self.fields["student_id"], 0, 0)
        add_form_field(form, "Subject ID", self.fields["subject_id"], 0, 2)
        add_form_field(form, "Session ID", self.fields["session_id"], 0, 4)
        add_form_field(form, "Date (YYYY-MM-DD)", self.fields["attendance_date"], 1, 0)
        add_form_field(form, "Status", self.fields["status"], 1, 2, ATTENDANCE_STATUSES)
        add_button_row(form, (("Record", self.add), ("Clear", self.clear)), row=2)
        table = ttk.Frame(self.frame)
        table.pack(fill="both", expand=True, pady=(10, 0))
        self.tree = create_tree(
            table,
            (
                "attendance_id",
                "student_id",
                "subject_id",
                "session_id",
                "attendance_date",
                "status",
            ),
            (140, 130, 130, 130, 140, 100),
        )

    def add(self) -> None:
        service = self.context.services.subject_attendance
        if service is None:
            self.context.feedback.error("Subject attendance service is unavailable.")
            return
        self.context.runner.run(
            lambda: service.add({key: value.get() for key, value in self.fields.items()}),
            "Subject attendance recorded successfully.",
            self._after_change,
        )

    def clear(self) -> None:
        for variable in self.fields.values():
            variable.set("")
        self.fields["status"].set(ATTENDANCE_STATUSES[0])

    def _after_change(self) -> None:
        self.clear()
        self.context.refresh_all()

    def refresh(self) -> None:
        service = self.context.services.subject_attendance
        if service is not None:
            replace_rows(
                self.tree,
                [
                    (
                        str(row["attendance_id"]),
                        [
                            row.get(field, "")
                            for field in (
                                "attendance_id",
                                "student_id",
                                "subject_id",
                                "session_id",
                                "attendance_date",
                                "status",
                            )
                        ],
                    )
                    for row in service.list()
                ],
            )
