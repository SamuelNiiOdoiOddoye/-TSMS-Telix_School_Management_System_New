from django.test import TestCase

from records.importers import ApprovedRecordImporter
from records.models import Student
from tests.factories import create_school


class ApprovedRecordImporterTests(TestCase):
    def test_import_is_duplicate_safe_and_reports_rejections(self):
        school = create_school()
        importer = ApprovedRecordImporter(school.pk)
        outcome = importer.students([
            {"student_id": "STU-1", "first_name": "Ama", "last_name": "Mensah"},
            {"student_id": "STU-2", "first_name": "", "last_name": "Mensah"},
        ])
        self.assertEqual(outcome.created, 1)
        self.assertEqual(len(outcome.rejected), 1)
        duplicate = importer.students([{"student_id": "STU-1", "first_name": "Ama", "last_name": "Mensah"}])
        self.assertEqual(duplicate.created, 0)
        self.assertEqual(Student.objects.filter(school=school).count(), 1)
