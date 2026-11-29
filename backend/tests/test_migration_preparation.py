from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

from django.core.management import call_command, get_commands
from django.core.management.base import CommandError
from django.test import SimpleTestCase

from schoolops.management.commands.prepare_legacy_migration import _build_report


FIXTURE_DIR = Path(__file__).parent / "fixtures" / "legacy_migration"


class MigrationPreparationTests(SimpleTestCase):
    def test_synthetic_fixture_detects_duplicates_and_reconstructs_relationships(self):
        report = _build_report(FIXTURE_DIR)

        self.assertEqual(report["mode"], "dry-run")
        self.assertEqual(report["database_writes"], 0)
        self.assertEqual(report["records_imported"], 0)
        self.assertEqual(
            report["source_inventory"]["enrollments.json"]["duplicate_key_count"], 1
        )
        enrollment_class = next(
            relation
            for relation in report["relationship_reconstruction"]
            if relation["source"] == "enrollments.json" and relation["field"] == "class_id"
        )
        self.assertEqual(enrollment_class["resolved_count"], 2)
        self.assertEqual(enrollment_class["unresolved_count"], 0)
        self.assertGreater(report["validation"]["unresolved_relationships"], 0)
        self.assertEqual(report["validation"]["records_with_invalid_values"], 1)

    def test_report_contains_schema_metadata_but_not_record_values(self):
        report = _build_report(FIXTURE_DIR)
        serialized = json.dumps(report)

        self.assertIn("student_id", serialized)
        self.assertNotIn("SYN-STU-001", serialized)
        self.assertNotIn("Synthetic Student", serialized)

    def test_management_command_writes_report_and_log_without_database_access(self):
        report_capture: dict[str, object] = {}
        saved_reports: list[str] = []
        saved_logs: list[str] = []
        report = _build_report(FIXTURE_DIR)

        def capture_write(path: Path, text: str, **kwargs):
            report_capture[path.name] = text
            saved_reports.append(text)
            return len(text)

        def capture_log_open(path: Path, *args, **kwargs):
            report_capture[path.name] = ""

            class LogWriter:
                def __enter__(self):
                    return self

                def __exit__(self, *exc_info):
                    return False

                def write(self, text: str):
                    report_capture[path.name] = text
                    saved_logs.append(text)

            return LogWriter()

        with (
            patch(
                "schoolops.management.commands.prepare_legacy_migration._build_report",
                return_value=report,
            ),
            patch("schoolops.management.commands.prepare_legacy_migration.Path.mkdir"),
            patch(
                "schoolops.management.commands.prepare_legacy_migration.Path.write_text",
                capture_write,
            ),
            patch(
                "schoolops.management.commands.prepare_legacy_migration.Path.open",
                capture_log_open,
            ),
        ):
            for _ in range(2):
                call_command(
                    "prepare_legacy_migration",
                    source_dir=FIXTURE_DIR,
                    output_dir=Path(__file__).parent / "migration-test-output",
                    stdout=None,
                )

        saved_report = json.loads(report_capture["migration-preparation-report.json"])
        self.assertEqual(saved_report["records_imported"], 0)
        self.assertIn("database_writes=0", report_capture["migration-preparation.log"])
        self.assertEqual(len(saved_reports), 2)
        self.assertEqual(len(saved_logs), 2)

    def test_command_refuses_to_write_reports_inside_source_directory(self):
        self.assertIn("prepare_legacy_migration", get_commands())
        with self.assertRaises(CommandError):
            call_command(
                "prepare_legacy_migration",
                source_dir=FIXTURE_DIR,
                output_dir=FIXTURE_DIR / "reports",
            )
