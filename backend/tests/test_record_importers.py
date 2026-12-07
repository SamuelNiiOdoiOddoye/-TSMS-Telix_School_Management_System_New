from django.test import TestCase

from records.importers import ApprovedRecordImporter, ImportOutcome
from records.models import Attendance, Enrollment, Payment, Student
from tests.factories import create_school


class ApprovedRecordImporterTests(TestCase):
    def test_import_is_duplicate_safe_and_reports_rejections(self):
        school = create_school()
        importer = ApprovedRecordImporter(school.pk)
        outcome = importer.students(
            [
                {"student_id": "STU-1", "first_name": "Ama", "last_name": "Mensah"},
                {"student_id": "STU-2", "first_name": "", "last_name": "Mensah"},
            ]
        )
        self.assertEqual(outcome.created, 1)
        self.assertEqual(len(outcome.rejected), 1)
        duplicate = importer.students(
            [{"student_id": "STU-1", "first_name": "Ama", "last_name": "Mensah"}]
        )
        self.assertEqual(duplicate.created, 0)
        self.assertEqual(Student.objects.filter(school=school).count(), 1)

    def test_imports_dependent_enrollment_payment_and_attendance_records(self):
        school = create_school()
        importer = ApprovedRecordImporter(school.pk)
        importer.students([{"student_id": "STU-1", "first_name": "Ama", "last_name": "Mensah"}])
        importer.subjects([{"subject_id": "SUB-1", "name": "Mathematics"}])

        enrollment = importer.enrollments(
            [
                {
                    "enrollment_id": "ENR-1",
                    "student_id": "STU-1",
                    "class_name": "Basic 6",
                    "starts_on": "2026-01-01",
                }
            ]
        )
        payment = importer.payments(
            [
                {
                    "payment_id": "PAY-1",
                    "student_id": "STU-1",
                    "payment_date": "2026-01-15",
                    "amount": "100.00",
                    "reference": "R-1",
                }
            ]
        )
        attendance = importer.attendance(
            [
                {
                    "attendance_id": "ATT-1",
                    "student_id": "STU-1",
                    "subject_id": "SUB-1",
                    "attendance_date": "2026-01-16",
                    "session_id": "AM",
                    "status": "Present",
                }
            ]
        )

        self.assertEqual(enrollment, ImportOutcome(1, ()))
        self.assertEqual(payment, ImportOutcome(1, ()))
        self.assertEqual(attendance, ImportOutcome(1, ()))
        self.assertEqual(Enrollment.objects.filter(school=school).count(), 1)
        self.assertEqual(Payment.objects.filter(school=school).count(), 1)
        self.assertEqual(Attendance.objects.filter(school=school).count(), 1)

    def test_dependent_import_rejects_unknown_references_and_invalid_values(self):
        school = create_school()
        importer = ApprovedRecordImporter(school.pk)
        outcome = importer.payments(
            [
                {
                    "payment_id": "PAY-1",
                    "student_id": "UNKNOWN",
                    "payment_date": "not-a-date",
                    "amount": "0",
                }
            ]
        )
        self.assertEqual(outcome.created, 0)
        self.assertEqual(len(outcome.rejected), 1)
