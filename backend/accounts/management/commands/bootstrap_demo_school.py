"""Create a disposable school with synthetic records for acceptance testing."""

from __future__ import annotations

import os
import uuid

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from accounts.models import ACCESS_ADMIN, Permission, PermissionProfile, User
from records.models import Attendance, Enrollment, Payment, Student, Subject, Teacher
from tenancy.context import set_current_tenant
from tenancy.models import School


class Command(BaseCommand):
    help = "Create a synthetic school, administrator, and disposable records."

    def add_arguments(self, parser) -> None:
        parser.add_argument("--school-slug", default="demo-school")
        parser.add_argument("--email", default="admin@demo.invalid")
        parser.add_argument("--password", default=None)
        parser.add_argument("--school-id", type=uuid.UUID, default=uuid.uuid4())

    def handle(self, *args, **options) -> None:
        password = options["password"] or os.environ.get("TELIX_DEMO_ADMIN_PASSWORD")
        if not password:
            raise CommandError(
                "Provide --password or TELIX_DEMO_ADMIN_PASSWORD for disposable demo data."
            )
        school_id = options["school_id"]
        if (
            School.objects.filter(pk=school_id).exists()
            or School.objects.filter(slug=options["school_slug"]).exists()
        ):
            raise CommandError("The demo school already exists; choose a new school ID or slug.")
        with transaction.atomic():
            set_current_tenant(school_id)
            school = School.objects.create(
                id=school_id, name="Telix Demo School", slug=options["school_slug"]
            )
            profile = PermissionProfile.objects.create(
                school=school, name="Demo Administrator", access_category=ACCESS_ADMIN
            )
            permissions = [
                Permission.objects.get_or_create(code=code, defaults={"label": code})[0]
                for code in [
                    "school.view",
                    "records.manage",
                    "accounts.manage",
                    "students.manage",
                    "finance.manage",
                    "attendance.manage",
                ]
            ]
            profile.permission_catalog.set(permissions)
            User.objects.create_user(
                options["email"],
                password,
                school=school,
                access_category=ACCESS_ADMIN,
                official_position="headteacher_principal",
                permission_profile=profile,
                first_name="Demo",
                last_name="Administrator",
            )
            student = Student.objects.create(
                school=school, external_id="DEMO-STU-001", first_name="Ama", last_name="Mensah"
            )
            teacher = Teacher.objects.create(
                school=school,
                external_id="DEMO-TCH-001",
                first_name="Kofi",
                last_name="Owusu",
                email="teacher@demo.invalid",
            )
            subject = Subject.objects.create(
                school=school, external_id="DEMO-MATH", name="Mathematics"
            )
            Enrollment.objects.create(
                school=school,
                external_id="DEMO-ENR-001",
                student=student,
                class_name="Basic 6",
                starts_on="2026-01-01",
            )
            Payment.objects.create(
                school=school,
                external_id="DEMO-PAY-001",
                student=student,
                payment_date="2026-01-15",
                amount="100.00",
                reference="DEMO-RECEIPT-001",
            )
            Attendance.objects.create(
                school=school,
                external_id="DEMO-ATT-001",
                student=student,
                attendance_date="2026-01-15",
                subject=subject,
                session_id="DEMO-SESSION-001",
                status="Present",
            )
        self.stdout.write(
            self.style.SUCCESS(
                f"Created synthetic demo school {school.slug} with administrator {options['email']} and teacher {teacher.external_id}."
            )
        )
