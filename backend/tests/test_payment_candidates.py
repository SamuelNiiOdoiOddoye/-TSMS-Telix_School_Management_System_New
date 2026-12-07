from django.test import TestCase
from rest_framework.test import APIClient

from tests.factories import create_profile, create_school, create_user
from records.models import AuditEvent, Student


class PaymentCandidateApiTests(TestCase):
    def test_statement_candidate_is_pending_until_reviewed(self):
        school = create_school()
        profile = create_profile(school, permissions=["school.view", "records.manage"])
        user = create_user(school, profile)
        client = APIClient()
        client.force_authenticate(user)
        response = client.post(
            "/api/v1/records/payment-candidates/",
            {
                "external_id": "TX-1",
                "transaction_date": "2026-12-07",
                "amount": "25.00",
                "reference": "TX-1",
                "description": "Fees",
                "source": "bank-csv",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["status"], "pending_review")
        student = Student.objects.create(
            school=school, external_id="STU-1", first_name="Ama", last_name="Mensah"
        )
        approved = client.post(
            f"/api/v1/records/payment-candidates/{response.data['id']}/approve/",
            {"student_id": str(student.id)},
            format="json",
        )
        self.assertEqual(approved.status_code, 201)
        self.assertEqual(approved.data["candidate"]["status"], "approved")
        self.assertEqual(
            AuditEvent.objects.filter(school=school, action="payment.candidate.approved").count(), 1
        )
        audit_response = client.get("/api/v1/records/audit-events/")
        self.assertEqual(audit_response.status_code, 200)
        self.assertEqual(audit_response.data[0]["action"], "payment.candidate.approved")
        second = client.post(
            f"/api/v1/records/payment-candidates/{response.data['id']}/approve/",
            {"student_id": str(student.id)},
            format="json",
        )
        self.assertEqual(second.status_code, 409)
