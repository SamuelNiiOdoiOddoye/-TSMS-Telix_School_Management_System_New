"""Local V1 leave, benefits, and payroll workspace."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from telix.ui.tabs.base import BaseTab, TabContext
from telix.hr.service import StaffHRService
from telix.ui.widgets.forms import add_button_row, add_form_field
from telix.ui.widgets.tables import create_tree, replace_rows


class HRTab(BaseTab):
    key = "hr"
    title = "Staff HR & Payroll"

    def __init__(self, notebook: ttk.Notebook, context: TabContext) -> None:
        super().__init__(notebook, context)
        self.values = {
            key: tk.StringVar()
            for key in (
                "teacher_id",
                "leave_type",
                "annual_days",
                "carried_days",
                "starts_on",
                "ends_on",
                "reason",
                "benefit_name",
                "employee_amount",
                "employer_amount",
                "payroll_month",
            )
        }
        self.values["status"] = tk.StringVar(value="pending")
        self._build()

    def _build(self) -> None:
        notebook = ttk.Notebook(self.frame)
        notebook.pack(fill="both", expand=True)
        leave = ttk.Frame(notebook, padding=10)
        benefits = ttk.Frame(notebook, padding=10)
        payroll = ttk.Frame(notebook, padding=10)
        notebook.add(leave, text="Leave")
        notebook.add(benefits, text="Benefits")
        notebook.add(payroll, text="Payroll")
        self._build_leave(leave)
        self._build_benefits(benefits)
        self._build_payroll(payroll)

    def _build_leave(self, page: ttk.Frame) -> None:
        form = ttk.LabelFrame(page, text="Leave entitlement and request", padding=10)
        form.pack(fill="x")
        add_form_field(form, "Teacher ID", self.values["teacher_id"], 0, 0)
        add_form_field(form, "Leave type", self.values["leave_type"], 0, 2)
        add_form_field(form, "Annual days", self.values["annual_days"], 0, 4)
        add_form_field(form, "Carried days", self.values["carried_days"], 1, 0)
        add_form_field(form, "Start (YYYY-MM-DD)", self.values["starts_on"], 1, 2)
        add_form_field(form, "End (YYYY-MM-DD)", self.values["ends_on"], 1, 4)
        add_form_field(form, "Reason", self.values["reason"], 2, 0)
        add_button_row(
            form,
            (
                ("Set Entitlement", self.set_entitlement),
                ("Request Leave", self.request_leave),
                ("Approve Selected", self.approve),
                ("Reject Selected", self.reject),
            ),
            row=3,
        )
        table = ttk.Frame(page)
        table.pack(fill="both", expand=True, pady=(10, 0))
        self.leave_tree = create_tree(
            table,
            ("leave_id", "teacher_id", "leave_type", "starts_on", "ends_on", "days", "status"),
            (140, 120, 130, 130, 130, 70, 100),
        )

    def _build_benefits(self, page: ttk.Frame) -> None:
        form = ttk.LabelFrame(page, text="Staff benefit", padding=10)
        form.pack(fill="x")
        add_form_field(form, "Teacher ID", self.values["teacher_id"], 0, 0)
        add_form_field(form, "Benefit name", self.values["benefit_name"], 0, 2)
        add_form_field(form, "Employee amount", self.values["employee_amount"], 0, 4)
        add_form_field(form, "Employer amount", self.values["employer_amount"], 1, 0)
        add_button_row(
            form, (("Save Benefit", self.save_benefit), ("Refresh", self.refresh)), row=2
        )
        table = ttk.Frame(page)
        table.pack(fill="both", expand=True, pady=(10, 0))
        self.benefit_tree = create_tree(
            table,
            ("benefit_id", "teacher_id", "name", "employee_amount", "employer_amount", "status"),
            (140, 120, 220, 140, 140, 100),
        )

    def _build_payroll(self, page: ttk.Frame) -> None:
        form = ttk.LabelFrame(page, text="Monthly payroll calculation", padding=10)
        form.pack(fill="x")
        add_form_field(form, "Teacher ID", self.values["teacher_id"], 0, 0)
        add_form_field(form, "Month (YYYY-MM)", self.values["payroll_month"], 0, 2)
        ttk.Button(form, text="Calculate Payroll", command=self.calculate).grid(
            row=0, column=4, padx=8, pady=5
        )
        self.payroll_text = tk.StringVar(value="No payroll calculation yet.")
        ttk.Label(page, textvariable=self.payroll_text, style="Subtitle.TLabel").pack(
            anchor="w", pady=12
        )

    def _service(self) -> StaffHRService | None:
        if self.context.services.hr is None:
            self.context.feedback.error("HR service is unavailable.")
        return self.context.services.hr

    def set_entitlement(self) -> None:
        service = self._service()
        if service:
            self.context.runner.run(
                lambda: service.set_entitlement(
                    {
                        key: self.values[key].get()
                        for key in ("teacher_id", "leave_type", "annual_days", "carried_days")
                    }
                ),
                "Leave entitlement saved.",
                self.context.refresh_all,
            )

    def request_leave(self) -> None:
        service = self._service()
        if service:
            self.context.runner.run(
                lambda: service.request_leave(
                    {
                        key: self.values[key].get()
                        for key in ("teacher_id", "leave_type", "starts_on", "ends_on", "reason")
                    }
                ),
                "Leave request submitted.",
                self.context.refresh_all,
            )

    def _decide(self, status: str) -> None:
        selection = self.leave_tree.selection()
        service = self._service()
        if service and selection:
            self.context.runner.run(
                lambda: service.decide_leave(
                    selection[0], status, self.context.services.authorization.role
                ),
                f"Leave request {status}.",
                self.context.refresh_all,
            )
        elif service:
            self.context.feedback.error("Select a leave request first.")

    def approve(self) -> None:
        self._decide("approved")

    def reject(self) -> None:
        self._decide("rejected")

    def save_benefit(self) -> None:
        service = self._service()
        if service:
            self.context.runner.run(
                lambda: service.set_benefit(
                    {
                        "teacher_id": self.values["teacher_id"].get(),
                        "name": self.values["benefit_name"].get(),
                        "employee_amount": self.values["employee_amount"].get(),
                        "employer_amount": self.values["employer_amount"].get(),
                    }
                ),
                "Benefit saved.",
                self.context.refresh_all,
            )

    def calculate(self) -> None:
        service = self._service()
        if service:
            try:
                result = service.calculate_payroll(
                    self.values["teacher_id"].get(),
                    self.values["payroll_month"].get(),
                    self.context.services.teachers.list(),
                )
                self.payroll_text.set(
                    "Gross: GHS {gross_salary} · Employee benefits: GHS {employee_benefits} · Net: GHS {net_pay} · Employer cost: GHS {total_employer_cost}".format(
                        **result
                    )
                )
            except Exception as error:
                self.context.feedback.error(str(error))

    def refresh(self) -> None:
        service = self.context.services.hr
        if service is None:
            return
        leave = service.list_leave()
        replace_rows(
            self.leave_tree,
            [
                (
                    str(row["leave_id"]),
                    [
                        row.get(field, "")
                        for field in (
                            "leave_id",
                            "teacher_id",
                            "leave_type",
                            "starts_on",
                            "ends_on",
                            "days",
                            "status",
                        )
                    ],
                )
                for row in leave
            ],
        )
        benefits = service.list_benefits()
        replace_rows(
            self.benefit_tree,
            [
                (
                    str(row["benefit_id"]),
                    [
                        row.get(field, "")
                        for field in (
                            "benefit_id",
                            "teacher_id",
                            "name",
                            "employee_amount",
                            "employer_amount",
                            "status",
                        )
                    ],
                )
                for row in benefits
            ],
        )
