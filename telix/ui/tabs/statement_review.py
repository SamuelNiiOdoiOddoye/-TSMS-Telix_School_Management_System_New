"""Desktop review-first statement import workflow."""

from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import filedialog, ttk
from telix.ui.tabs.base import BaseTab, TabContext
from telix.ui.widgets.tables import create_tree, replace_rows


class StatementReviewTab(BaseTab):
    key = "statement_review"
    title = "Statement Review"

    def __init__(self, notebook: ttk.Notebook, context: TabContext) -> None:
        super().__init__(notebook, context)
        self.student_id = tk.StringVar()
        self.candidates: list[dict[str, object]] = []
        ttk.Label(
            self.frame,
            text="Import a CSV statement; candidates remain pending until explicitly approved.",
            style="Subtitle.TLabel",
        ).pack(anchor="w")
        controls = ttk.Frame(self.frame)
        controls.pack(fill="x", pady=10)
        ttk.Button(controls, text="Import CSV", command=self.import_csv).pack(side="left")
        ttk.Label(controls, text="Student ID for selected candidate").pack(
            side="left", padx=(16, 6)
        )
        ttk.Entry(controls, textvariable=self.student_id, width=24).pack(side="left")
        ttk.Button(controls, text="Approve Selected", command=self.approve).pack(
            side="left", padx=8
        )
        ttk.Button(controls, text="Reject Selected", command=self.reject).pack(side="left")
        table = ttk.Frame(self.frame)
        table.pack(fill="both", expand=True)
        self.tree = create_tree(
            table,
            ("candidate_id", "payment_date", "amount", "description", "status"),
            (160, 140, 120, 320, 140),
        )

    def import_csv(self) -> None:
        path = filedialog.askopenfilename(filetypes=(("CSV files", "*.csv"), ("All files", "*.*")))
        if path:
            service = self.context.services.statements
            if service is not None:
                imported: list[dict[str, object]] = []

                def operation() -> None:
                    imported.extend(service.import_csv(Path(path)))

                self.context.runner.run(
                    operation,
                    "Statement candidates imported for review.",
                    lambda: self._set_candidates(imported),
                )

    def _set_candidates(self, candidates: list[dict[str, object]]) -> None:
        self.candidates = candidates
        self.refresh()

    def approve(self) -> None:
        selection = self.tree.selection()
        service = self.context.services.statements
        if not selection or service is None:
            self.context.feedback.error("Select a pending candidate and enter a student ID.")
            return
        candidate = next(
            (item for item in self.candidates if str(item.get("candidate_id")) == selection[0]),
            None,
        )
        if candidate is None or not self.student_id.get().strip():
            self.context.feedback.error("Select a pending candidate and enter a student ID.")
            return
        self.context.runner.run(
            lambda: service.approve(candidate, self.student_id.get().strip()),
            "Statement candidate approved and posted.",
            self._after_approve,
        )

    def _after_approve(self) -> None:
        self.candidates = [
            candidate
            for candidate in self.candidates
            if candidate.get("candidate_id") != self.tree.selection()[0]
        ]
        self.refresh()
        self.context.refresh_all()

    def reject(self) -> None:
        selection = self.tree.selection()
        service = self.context.services.statements
        if not selection or service is None:
            self.context.feedback.error("Select a pending candidate to reject.")
            return
        self.context.runner.run(
            lambda: service.reject(selection[0]),
            "Statement candidate rejected.",
            self._after_approve,
        )

    def refresh(self) -> None:
        replace_rows(
            self.tree,
            [
                (
                    str(row["candidate_id"]),
                    [
                        row.get(field, "")
                        for field in (
                            "candidate_id",
                            "payment_date",
                            "amount",
                            "description",
                            "status",
                        )
                    ],
                )
                for row in self.candidates
            ],
        )
