"""Create a school's first profiles and administrator exactly once."""

from __future__ import annotations

import getpass
import os
import uuid

from django.contrib.auth.password_validation import validate_password
from django.core.management.base import BaseCommand, CommandError
from django.db import IntegrityError, transaction

from accounts.models import ACCESS_ADMIN, ACCESS_STAFF, PermissionProfile, User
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

    def handle(self, *args, **options) -> None:
        tenant_id = options["school_id"]
        password = os.environ.get("TELIX_BOOTSTRAP_ADMIN_PASSWORD")
        if password is None:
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
                school = School.objects.create(
                    id=tenant_id,
                    name=options["school_name"].strip(),
                    slug=options["school_slug"].strip().lower(),
                )
                admin_profile = PermissionProfile.objects.create(
                    school=school,
                    name="School Administrator",
                    access_category=ACCESS_ADMIN,
                    permissions=[
                        "accounts.manage",
                        "school.view",
                        "students.view",
                        "students.manage",
                        "academics.manage",
                        "attendance.manage",
                        "finance.view",
                        "finance.manage",
                        "reports.export",
                        "system.manage",
                    ],
                )
                PermissionProfile.objects.create(
                    school=school,
                    name="School Staff",
                    access_category=ACCESS_STAFF,
                    permissions=["school.view"],
                )
                user = User(
                    email=User.objects.normalize_email_address(options["email"]),
                    school=school,
                    access_category=ACCESS_ADMIN,
                    official_position=options["position"].strip(),
                    first_name=options["first_name"].strip(),
                    last_name=options["last_name"].strip(),
                    permission_profile=admin_profile,
                    is_active=True,
                )
                validate_password(password, user)
                user.set_password(password)
                user.full_clean(exclude=["last_login"])
                user.save()
        except IntegrityError as exc:
            raise CommandError("Bootstrap conflicted with an existing school or account.") from exc

        self.stdout.write(
            self.style.SUCCESS(
                f"Created school {school.name} ({school.pk}) and its first administrator."
            )
        )
