"""Transactional safeguards for the first-administrator provisioning command."""

import os
import uuid
from unittest.mock import patch

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase

from accounts.models import User
from accounts.permissions import effective_permissions
from tenancy.models import School


class BootstrapAdminTests(TestCase):
    def call_bootstrap(self, **kwargs) -> None:
        call_command(
            "bootstrap_school_admin",
            school_name=kwargs.get("name", "Provision Test School"),
            school_slug=kwargs.get("slug", "provision-test-school"),
            school_id=kwargs.get("school_id", uuid.uuid4()),
            email=kwargs.get("email", "admin@provision.test"),
            position=kwargs.get("position", "headteacher_principal"),
            custom_position=kwargs.get("custom_position", ""),
        )

    @patch.dict(os.environ, {"TELIX_BOOTSTRAP_ADMIN_PASSWORD": "Redwood-Q7!Asynchronous"})
    def test_valid_bootstrap_is_repeatable_without_replacement(self) -> None:
        school_id = uuid.uuid4()
        self.call_bootstrap(school_id=school_id)
        with self.assertRaises(CommandError):
            self.call_bootstrap(school_id=school_id)
        self.assertEqual(School.objects.count(), 1)
        self.assertEqual(User.objects.count(), 1)
        admin = User.objects.get()
        self.assertTrue(
            {
                "school.manage",
                "staff.manage",
                "students.manage",
                "admissions.manage",
                "academics.view",
                "attendance.view",
                "assessments.manage",
                "finance.manage",
                "documents.manage",
                "audit.view",
                "devices.manage",
                "backups.view",
            }
            <= effective_permissions(admin)
        )

    @patch.dict(os.environ, {"TELIX_BOOTSTRAP_ADMIN_PASSWORD": "weak"})
    def test_weak_password_rolls_back_all_created_records(self) -> None:
        with self.assertRaises(CommandError):
            self.call_bootstrap()
        self.assertEqual(School.objects.count(), 0)
        self.assertEqual(User.objects.count(), 0)

    @patch.dict(os.environ, {"TELIX_BOOTSTRAP_ADMIN_PASSWORD": "Redwood-Q7!Asynchronous"})
    def test_other_position_requires_custom_description(self) -> None:
        with self.assertRaises(CommandError):
            self.call_bootstrap(position="other")
        self.assertEqual(School.objects.count(), 0)

    @patch.dict(os.environ, {"TELIX_BOOTSTRAP_ADMIN_PASSWORD": "Redwood-Q7!Asynchronous"})
    def test_duplicate_slug_rolls_back_school_and_accounts(self) -> None:
        self.call_bootstrap()
        with self.assertRaises(CommandError):
            self.call_bootstrap(school_id=uuid.uuid4())
        self.assertEqual(School.objects.count(), 1)
        self.assertEqual(User.objects.count(), 1)

    def test_missing_password_environment_is_clear_in_noninteractive_execution(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            with patch("sys.stdin.isatty", return_value=False):
                with self.assertRaisesRegex(CommandError, "TELIX_BOOTSTRAP_ADMIN_PASSWORD"):
                    self.call_bootstrap()
