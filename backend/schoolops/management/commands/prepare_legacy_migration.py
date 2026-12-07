"""Build a metadata-only preparation report for the legacy JSON collections."""

from __future__ import annotations

import json
from collections import Counter
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError


SOURCE_MAP: dict[str, dict[str, Any]] = {
    "student_records.json": {
        "target": "schoolops.Student",
        "id": "student_id",
        "required": ["student_id", "name"],
        "aliases": {"student_id": ["ID"], "name": ["Name"]},
        "fields": {
            "student_id": "admission_number (format conversion required)",
            "name": "first_name + last_name (split required)",
            "date_of_birth": "date_of_birth",
            "status": "status (choice normalization required)",
        },
        "manual_review": [
            "class_name -> Enrollment/ClassGroup",
            "gender",
            "address",
            "medical_info",
            "parent fields",
        ],
        "duplicates": [["student_id"]],
        "relationships": [],
    },
    "teacher_records.json": {
        "target": "schoolops.StaffMember",
        "id": "teacher_id",
        "required": ["teacher_id", "name"],
        "aliases": {
            "teacher_id": ["Teacher ID", "TID"],
            "name": ["Teacher Name"],
        },
        "fields": {
            "teacher_id": "staff_number",
            "name": "first_name + last_name (split required)",
            "email": "email",
            "phone": "phone",
        },
        "manual_review": [
            "salary",
            "class_name -> ClassGroup/TeachingAssignment",
            "gender",
            "medical_info",
            "emergency_contact",
        ],
        "duplicates": [["teacher_id"]],
        "relationships": [],
    },
    "academic_records.json": {
        "target": "schoolops.AssessmentResult",
        "id": "academic_id",
        "required": ["academic_id", "student_id"],
        "aliases": {
            "academic_id": ["ID"],
            "student_id": ["Student ID"],
            "subject": ["Subject"],
            "term": ["Term"],
            "academic_year": ["Academic Year"],
        },
        "fields": {
            "student_id": "student (relationship lookup)",
            "subject_id": "assessment.subject (relationship lookup)",
            "academic_year_id": "assessment.academic_year (relationship lookup)",
            "term_id": "assessment.term (relationship lookup)",
            "score": "score",
        },
        "manual_review": [
            "Create/link Assessment; legacy subject and term labels may need reconciliation"
        ],
        "duplicates": [["academic_id"]],
        "relationships": [
            ["student_id", "student_records.json", "student_id"],
            ["subject_id", "subjects.json", "subject_id"],
            ["academic_year_id", "academic_years.json", "academic_year_id"],
            ["term_id", "terms.json", "term_id"],
        ],
    },
    "classes.json": {
        "target": "schoolops.ClassGroup",
        "id": "class_id",
        "required": ["class_id"],
        "fields": {"name": "name"},
        "manual_review": [
            "class_id needs a stable external-key strategy; code must be assigned",
            "academic year, branch, and class teacher must be resolved",
        ],
        "duplicates": [["class_id"]],
        "relationships": [],
    },
    "subjects.json": {
        "target": "schoolops.Subject",
        "id": "subject_id",
        "required": ["subject_id"],
        "fields": {"name": "name", "code": "code"},
        "manual_review": [
            "subject_id needs a stable external-key strategy if it is not the subject code"
        ],
        "duplicates": [["subject_id"]],
        "relationships": [],
    },
    "academic_years.json": {
        "target": "schoolops.AcademicYear",
        "id": "academic_year_id",
        "required": ["academic_year_id"],
        "fields": {"name": "name", "start_date": "starts_on", "end_date": "ends_on"},
        "manual_review": ["academic_year_id needs a stable external-key strategy"],
        "duplicates": [["academic_year_id"]],
        "relationships": [],
    },
    "terms.json": {
        "target": "schoolops.Term",
        "id": "term_id",
        "required": ["term_id", "academic_year_id"],
        "fields": {
            "name": "name",
            "start_date": "starts_on",
            "end_date": "ends_on",
            "academic_year_id": "academic_year (relationship lookup)",
        },
        "manual_review": ["term_id needs a stable external-key strategy"],
        "duplicates": [["term_id"]],
        "relationships": [["academic_year_id", "academic_years.json", "academic_year_id"]],
    },
    "enrollments.json": {
        "target": "schoolops.Enrollment",
        "id": "enrollment_id",
        "required": ["enrollment_id", "student_id", "class_id", "academic_year_id"],
        "fields": {
            "student_id": "student (relationship lookup)",
            "class_id": "class_group (relationship lookup)",
            "academic_year_id": "academic_year (relationship lookup)",
            "start_date": "enrolled_on",
            "status": "status (choice normalization required)",
        },
        "manual_review": [
            "end_date has no direct target field; preserve enrollment history separately"
        ],
        "duplicates": [["enrollment_id"], ["student_id", "academic_year_id"]],
        "relationships": [
            ["student_id", "student_records.json", "student_id"],
            ["class_id", "classes.json", "class_id"],
            ["academic_year_id", "academic_years.json", "academic_year_id"],
        ],
    },
    "teacher_assignments.json": {
        "target": "schoolops.TeachingAssignment",
        "id": "assignment_id",
        "required": ["assignment_id"],
        "fields": {},
        "manual_review": [
            "Resolve staff and subject; target requires class_group and term not present in legacy assignment"
        ],
        "duplicates": [["assignment_id"]],
        "relationships": [
            ["teacher_id", "teacher_records.json", "teacher_id"],
            ["subject_id", "subjects.json", "subject_id"],
            ["academic_year_id", "academic_years.json", "academic_year_id"],
        ],
    },
    "attendance_records.json": {
        "target": "schoolops.AttendanceRecord",
        "id": "attendance_id",
        "required": [
            "attendance_id",
            "student_id",
            "class_id",
            "academic_year_id",
            "enrollment_id",
            "attendance_date",
            "status",
        ],
        "fields": {
            "student_id": "student (relationship lookup)",
            "class_id": "class_group (relationship lookup)",
            "attendance_date": "attendance_date",
            "status": "status (choice normalization required)",
        },
        "manual_review": [
            "Confirm status vocabulary and class/year consistency; legacy IDs are lookup keys, not Django UUID primary keys"
        ],
        "duplicates": [["attendance_id"], ["student_id", "class_id", "attendance_date"]],
        "relationships": [
            ["student_id", "student_records.json", "student_id"],
            ["class_id", "classes.json", "class_id"],
            ["enrollment_id", "enrollments.json", "enrollment_id"],
        ],
    },
    "payments.json": {
        "target": "schoolops.FeePayment",
        "id": "payment_id",
        "required": ["payment_id", "student_id", "payment_date", "amount"],
        "fields": {
            "student_id": "student (relationship lookup)",
            "payment_id": "receipt_number",
            "payment_date": "paid_at (date/time conversion required)",
            "amount": "amount (decimal validation required)",
        },
        "manual_review": ["Payment method and receipt-number uniqueness must be reviewed"],
        "duplicates": [["payment_id"]],
        "relationships": [["student_id", "student_records.json", "student_id"]],
    },
    "expenses.json": {
        "target": None,
        "id": "expense_id",
        "required": ["expense_id", "expense_date", "category", "description", "amount"],
        "fields": {},
        "manual_review": ["No equivalent schoolops model exists"],
        "duplicates": [["expense_id"]],
        "relationships": [],
    },
    "assessment_records.json": {
        "target": "schoolops.Assessment / AssessmentResult",
        "id": "assessment_id",
        "required": ["assessment_id"],
        "fields": {
            "student_id": "AssessmentResult.student (relationship lookup)",
            "subject_id": "Assessment.subject (relationship lookup)",
            "academic_year_id": "Assessment.academic_year (relationship lookup)",
            "term_id": "Assessment.term (relationship lookup)",
            "score": "AssessmentResult.score",
            "component": "Assessment.name (grouping rule required)",
        },
        "manual_review": [
            "Group score rows into Assessment records and assign class, assessment type, and maximum score"
        ],
        "duplicates": [["assessment_id"]],
        "relationships": [
            ["student_id", "student_records.json", "student_id"],
            ["subject_id", "subjects.json", "subject_id"],
            ["academic_year_id", "academic_years.json", "academic_year_id"],
            ["term_id", "terms.json", "term_id"],
        ],
    },
    "grading_profiles.json": {
        "target": None,
        "id": "profile_id",
        "required": [],
        "fields": {},
        "manual_review": ["No equivalent schoolops model exists"],
        "duplicates": [],
        "relationships": [],
    },
    "users.json": {
        "target": "accounts.User (manual security review required)",
        "id": "user_id",
        "required": [],
        "fields": {},
        "manual_review": [
            "Credentials, roles, and student links must not be copied without a security-approved migration"
        ],
        "duplicates": [],
        "relationships": [["student_id", "student_records.json", "student_id"]],
    },
}

DATE_RULES: dict[str, dict[str, Any]] = {
    "student_records.json": {"fields": ["date_of_birth"], "optional": ["date_of_birth"]},
    "teacher_records.json": {"fields": ["date_of_birth"], "optional": ["date_of_birth"]},
    "academic_years.json": {
        "fields": ["start_date", "end_date"],
        "ranges": [["start_date", "end_date"]],
    },
    "terms.json": {
        "fields": ["start_date", "end_date"],
        "ranges": [["start_date", "end_date"]],
    },
    "enrollments.json": {
        "fields": ["start_date", "end_date"],
        "optional": ["end_date"],
        "ranges": [["start_date", "end_date"]],
    },
    "attendance_records.json": {"fields": ["attendance_date"]},
    "payments.json": {"fields": ["payment_date"]},
    "expenses.json": {"fields": ["expense_date"]},
}


def _record_value(row: dict[str, Any], field: str, spec: dict[str, Any]) -> Any:
    value = row.get(field)
    if value is not None and str(value).strip():
        return value
    for alias in spec.get("aliases", {}).get(field, []):
        value = row.get(alias)
        if value is not None and str(value).strip():
            return value
    return None


def _normalized_key(value: Any) -> str:
    return str(value).strip().casefold()


def _analyze_collection(filename: str, records: list[Any], spec: dict[str, Any]) -> dict[str, Any]:
    field_counts: Counter[str] = Counter()
    invalid_rows = 0
    valid_objects: list[dict[str, Any]] = []
    for row in records:
        if not isinstance(row, dict):
            invalid_rows += 1
            continue
        valid_objects.append(row)
        field_counts.update(str(key) for key in row)

    missing_required = 0
    invalid_value_records = 0
    date_rules = DATE_RULES.get(filename, {})
    for row in valid_objects:
        if any(_record_value(row, field, spec) is None for field in spec["required"]):
            missing_required += 1
        parsed_dates: dict[str, date] = {}
        invalid_value = False
        for field in date_rules.get("fields", []):
            value = _record_value(row, field, spec)
            if value is None and field in date_rules.get("optional", []):
                continue
            try:
                parsed = date.fromisoformat(str(value))
                if parsed.isoformat() != str(value):
                    invalid_value = True
                else:
                    parsed_dates[field] = parsed
            except (TypeError, ValueError):
                invalid_value = True
        for start_field, end_field in date_rules.get("ranges", []):
            if (
                start_field in parsed_dates
                and end_field in parsed_dates
                and parsed_dates[end_field] < parsed_dates[start_field]
            ):
                invalid_value = True
        if filename == "attendance_records.json":
            status = row.get("status")
            if (
                status is not None
                and str(status).strip()
                and str(status).strip().casefold() not in {"present", "absent", "late", "excused"}
            ):
                invalid_value = True
        if invalid_value:
            invalid_value_records += 1

    duplicate_count = 0
    duplicate_groups: list[dict[str, Any]] = []
    for key_fields in spec["duplicates"]:
        seen: set[tuple[str, ...]] = set()
        duplicated: set[tuple[str, ...]] = set()
        for row in valid_objects:
            values = tuple(_normalized_key(_record_value(row, key, spec)) for key in key_fields)
            if any(not value for value in values):
                continue
            if values in seen:
                duplicated.add(values)
            seen.add(values)
        duplicate_count += len(duplicated)
        if duplicated:
            duplicate_groups.append({"fields": key_fields, "duplicate_key_count": len(duplicated)})

    return {
        "status": "valid" if invalid_rows == 0 else "invalid",
        "record_count": len(records),
        "object_record_count": len(valid_objects),
        "invalid_record_count": invalid_rows,
        "missing_required_record_count": missing_required,
        "invalid_value_record_count": invalid_value_records,
        "fields": sorted(field_counts),
        "field_occurrences": dict(sorted(field_counts.items())),
        "accepted_legacy_keys": spec.get("aliases", {}),
        "duplicate_key_count": duplicate_count,
        "duplicate_groups": duplicate_groups,
        "_records": valid_objects,
    }


def _build_report(source_dir: Path) -> dict[str, Any]:
    collections: dict[str, dict[str, Any]] = {}
    for filename, spec in SOURCE_MAP.items():
        path = source_dir / filename
        if not path.exists():
            collections[filename] = {
                "status": "missing",
                "record_count": 0,
                "object_record_count": 0,
                "invalid_record_count": 0,
                "missing_required_record_count": 0,
                "invalid_value_record_count": 0,
                "fields": [],
                "field_occurrences": {},
                "duplicate_key_count": 0,
                "duplicate_groups": [],
            }
            continue
        try:
            resolved_path = path.resolve(strict=True)
            resolved_path.relative_to(source_dir.resolve())
            with resolved_path.open("r", encoding="utf-8") as source_file:
                records = json.load(source_file)
        except (OSError, ValueError, json.JSONDecodeError):
            collections[filename] = {
                "status": "unreadable",
                "record_count": 0,
                "object_record_count": 0,
                "invalid_record_count": 0,
                "missing_required_record_count": 0,
                "invalid_value_record_count": 0,
                "fields": [],
                "field_occurrences": {},
                "duplicate_key_count": 0,
                "duplicate_groups": [],
            }
            continue
        if not isinstance(records, list):
            collections[filename] = {
                "status": "invalid",
                "record_count": 0,
                "object_record_count": 0,
                "invalid_record_count": 1,
                "missing_required_record_count": 0,
                "invalid_value_record_count": 0,
                "fields": [],
                "field_occurrences": {},
                "duplicate_key_count": 0,
                "duplicate_groups": [],
            }
            continue
        collections[filename] = _analyze_collection(filename, records, spec)

    relation_report: list[dict[str, Any]] = []
    collection_rows = {
        filename: collection.pop("_records", []) for filename, collection in collections.items()
    }
    for filename, spec in SOURCE_MAP.items():
        rows = collection_rows[filename]
        for field, target_filename, target_id in spec["relationships"]:
            target_rows = collection_rows[target_filename]
            target_ids = {
                _normalized_key(_record_value(row, target_id, SOURCE_MAP[target_filename]))
                for row in target_rows
                if _record_value(row, target_id, SOURCE_MAP[target_filename]) is not None
            }
            references = [
                _normalized_key(_record_value(row, field, spec))
                for row in rows
                if _record_value(row, field, spec) is not None
            ]
            relation_report.append(
                {
                    "source": filename,
                    "field": field,
                    "target": target_filename,
                    "target_field": target_id,
                    "reference_count": len(references),
                    "resolved_count": sum(reference in target_ids for reference in references),
                    "unresolved_count": sum(
                        reference not in target_ids for reference in references
                    ),
                }
            )

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "mode": "dry-run",
        "database_writes": 0,
        "records_imported": 0,
        "source_directory": str(source_dir),
        "field_mapping": {
            filename: {
                "target": spec["target"],
                "fields": spec["fields"],
                "accepted_legacy_keys": spec.get("aliases", {}),
                "manual_review": spec["manual_review"],
            }
            for filename, spec in SOURCE_MAP.items()
        },
        "source_inventory": collections,
        "duplicate_detection": {
            "duplicate_key_count": sum(
                collection["duplicate_key_count"] for collection in collections.values()
            )
        },
        "relationship_reconstruction": relation_report,
        "identifier_policy": (
            "Legacy string IDs are compared only as external relationship keys; this command "
            "does not assign them to Django UUID primary keys."
        ),
        "validation": {
            "invalid_collections": sum(
                item["status"] in {"invalid", "unreadable"} for item in collections.values()
            ),
            "invalid_records": sum(item["invalid_record_count"] for item in collections.values()),
            "records_missing_required_fields": sum(
                item["missing_required_record_count"] for item in collections.values()
            ),
            "records_with_invalid_values": sum(
                item["invalid_value_record_count"] for item in collections.values()
            ),
            "unresolved_relationships": sum(item["unresolved_count"] for item in relation_report),
        },
    }


class Command(BaseCommand):
    help = (
        "Inventory legacy JSON and write a metadata-only migration preparation report. "
        "This command always runs as a dry run and never imports records."
    )

    def add_arguments(self, parser) -> None:
        default_source = Path(settings.BASE_DIR).parent
        parser.add_argument(
            "--source-dir",
            type=Path,
            default=default_source,
            help="Directory containing the legacy JSON collections (default: repository root).",
        )
        parser.add_argument(
            "--output-dir",
            type=Path,
            default=Path.home() / ".telix" / "migration-preparation",
            help="Directory for the metadata-only report and append-only run log.",
        )

    def handle(self, *args, **options) -> None:
        source_dir = options["source_dir"].expanduser().resolve()
        output_dir = options["output_dir"].expanduser().resolve()
        if not source_dir.is_dir():
            raise CommandError(f"Source directory does not exist: {source_dir}")
        try:
            output_dir.relative_to(source_dir)
        except ValueError:
            pass
        else:
            raise CommandError("Output directory must not be inside the source directory.")
        report_path = output_dir / "migration-preparation-report.json"
        log_path = output_dir / "migration-preparation.log"
        if report_path == log_path:
            raise CommandError("Report and log paths must be different.")
        for output_path in (report_path, log_path):
            if output_path.is_symlink():
                raise CommandError(f"Refusing to overwrite a symbolic link: {output_path}")
            if output_path.exists():
                for filename in SOURCE_MAP:
                    source_path = source_dir / filename
                    if source_path.exists() and output_path.samefile(source_path):
                        raise CommandError(f"Refusing to overwrite a source file: {output_path}")

        report = _build_report(source_dir)
        safe_report = json.dumps(report, indent=2, ensure_ascii=False) + "\n"
        try:
            output_dir.mkdir(parents=True, exist_ok=True)
            report_path.write_text(safe_report, encoding="utf-8")
            summary = report["validation"]
            log_entry = (
                f"{report['generated_at']} mode=dry-run records_imported=0 database_writes=0 "
                f"collections={len(report['source_inventory'])} "
                f"duplicates={report['duplicate_detection']['duplicate_key_count']} "
                f"unresolved_relationships={summary['unresolved_relationships']} "
                f"invalid_records={summary['invalid_records']} "
                f"invalid_values={summary['records_with_invalid_values']} "
                f"missing_required={summary['records_missing_required_fields']}\n"
            )
            with log_path.open("a", encoding="utf-8") as log_file:
                log_file.write(log_entry)
        except OSError as error:
            raise CommandError(f"Could not write migration preparation report: {error}") from error

        self.stdout.write(f"Dry-run report: {report_path}")
        self.stdout.write(f"Run log: {log_path}")
        self.stdout.write("No records imported; no database writes performed.")
