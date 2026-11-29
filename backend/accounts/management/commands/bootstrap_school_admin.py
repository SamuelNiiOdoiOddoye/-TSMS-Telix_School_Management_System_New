"""Create a school's first profiles and administrator exactly once."""

from __future__ import annotations

import getpass
import os
import sys
import uuid

from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import IntegrityError, transaction

from accounts.models import ACCESS_ADMIN, ACCESS_STAFF, Permission, PermissionProfile, User
from tenancy.context import set_current_tenant
from tenancy.models import School


class Command(BaseCommand):
    help = (
        "Create an empty school and its first administrator; refuses to replace an existing school."
    )

    def add_arguments(self, parser) -> None:
        parser.add_argument("--school-name", required=True)
        parser.add_argument("--school-slug", required=True)
        parser.add_argument("--school-id", type=uuid.UUID, default=uuid.uuid4())
        parser.add_argument("--email", required=True)
        parser.add_argument("--first-name", default="")
        parser.add_argument("--last-name", default="")
        parser.add_argument("--position", default="headteacher_principal")
        parser.add_argument("--custom-position", default="")

    def handle(self, *args, **options) -> None:
        tenant_id = options["school_id"]
        password = os.environ.get("TELIX_BOOTSTRAP_ADMIN_PASSWORD")
        if password is None:
            if not sys.stdin.isatty():
                raise CommandError(
                    "TELIX_BOOTSTRAP_ADMIN_PASSWORD is required in non-interactive execution."
                )
            password = getpass.getpass("Initial administrator password: ")
            confirmation = getpass.getpass("Confirm password: ")
            if password != confirmation:
                raise CommandError("Passwords do not match.")

        try:
            with transaction.atomic():
                set_current_tenant(tenant_id)
                if School.objects.filter(pk=tenant_id).exists():
                    raise CommandError(
                        "That school already exists; bootstrap never replaces accounts."
                    )
                school = School(
                    id=tenant_id,
                    name=options["school_name"].strip(),
                    slug=options["school_slug"].strip().lower(),
                )
                school.full_clean()
                school.save()
                admin_permissions = [
                    "accounts.manage",
                    "school.view",
                    "school.manage",
                    "staff.view",
                    "staff.manage",
                    "students.view",
                    "students.manage",
                    "admissions.view",
                    "admissions.manage",
                    "academics.view",
                    "academics.manage",
                    "attendance.view",
                    "attendance.manage",
                    "assessments.view",
                    "assessments.manage",
                    "finance.view",
                    "finance.manage",
                    "documents.view",
                    "documents.manage",
                    "audit.view",
                    "devices.view",
                    "devices.manage",
                    "backups.view",
                    "reports.export",
                    "system.manage",
                ]
                admin_profile = PermissionProfile.objects.create(
                    school=school,
                    name="School Administrator",
                    access_category=ACCESS_ADMIN,
                )
                admin_profile.permission_catalog.set(
                    [
                        Permission.objects.get_or_create(code=code, defaults={"label": code})[0]
                        for code in admin_permissions
                    ]
                )
                staff_profile = PermissionProfile.objects.create(
                    school=school,
                    name="School Staff",
                    access_category=ACCESS_STAFF,
                )
                school_view, _ = Permission.objects.get_or_create(
                    code="school.view", defaults={"label": "View school"}
                )
                staff_profile.permission_catalog.add(school_view)
                User.objects.create_user(
                    email=User.objects.normalize_email_address(options["email"]),
                    school=school,
                    access_category=ACCESS_ADMIN,
                    official_position=options["position"].strip(),
                    custom_position=options["custom_position"].strip(),
                    password=password,
                    permission_profile=admin_profile,
                    first_name=options["first_name"].strip(),
                    last_name=options["last_name"].strip(),
                    is_active=True,
                )
        except ValidationError as exc:
            messages = (
                exc.message_dict
                if hasattr(exc, "message_dict")
                else {"configuration": exc.messages}
            )
            raise CommandError(
                "Invalid bootstrap configuration: "
                + "; ".join(" ".join(values) for values in messages.values())
            ) from exc
        except IntegrityError as exc:
            raise CommandError("Bootstrap conflicted with an existing school or account.") from exc

        self.stdout.write(
            self.style.SUCCESS(
                f"Created school {school.name} ({school.pk}) and its first administrator."
            )
        )
