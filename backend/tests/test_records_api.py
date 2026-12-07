from django.test import TestCase
from rest_framework.test import APIClient

from tests.factories import create_profile, create_school, create_user


class RecordsApiTests(TestCase):
    def setUp(self):
        self.school = create_school()
        self.profile = create_profile(self.school, permissions=["school.view", "records.manage"])
        self.user = create_user(self.school, self.profile)
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    def test_student_create_and_list_are_school_scoped(self):
        response = self.client.post(
            "/api/v1/records/students/",
            {"external_id": "STU-1", "first_name": "Ama", "last_name": "Mensah"},
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        listed = self.client.get("/api/v1/records/students/")
        self.assertEqual(listed.status_code, 200)
        self.assertEqual([row["external_id"] for row in listed.data], ["STU-1"])

    def test_other_school_is_not_returned(self):
        other_school = create_school(name="Other School")
        other_profile = create_profile(other_school, permissions=["school.view", "records.manage"])
        other_user = create_user(other_school, other_profile, email="other@example.test")
        self.client.force_authenticate(other_user)
        self.client.post(
            "/api/v1/records/students/",
            {"external_id": "STU-2", "first_name": "Kojo", "last_name": "Mensah"},
            format="json",
        )
        self.client.force_authenticate(self.user)
        listed = self.client.get("/api/v1/records/students/")
        self.assertEqual(listed.data, [])
