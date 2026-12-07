from io import StringIO

from django.core.management import call_command
from django.test import TestCase

from records.models import Attendance, Payment, Student
from tenancy.models import School


class DemoBootstrapTests(TestCase):
    def test_demo_command_creates_synthetic_school_and_records(self):
        output = StringIO()
        call_command("bootstrap_demo_school", password="Demo-Safe-Password-908!", stdout=output)
        self.assertIn("synthetic demo school", output.getvalue())
        school = School.objects.get(slug="demo-school")
        self.assertTrue(school.users.filter(email="admin@demo.invalid").exists())
        self.assertEqual(Student.objects.filter(school=school).count(), 1)
        self.assertEqual(Payment.objects.filter(school=school).count(), 1)
        self.assertEqual(Attendance.objects.filter(school=school).count(), 1)
