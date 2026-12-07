from django.test import TestCase
from rest_framework.test import APIClient

from tests.factories import create_profile, create_school, create_user


class PaymentCandidateApiTests(TestCase):
    def test_statement_candidate_is_pending_until_reviewed(self):
        school = create_school()
        profile = create_profile(school, permissions=["school.view", "records.manage"])
        user = create_user(school, profile)
        client = APIClient()
        client.force_authenticate(user)
        response = client.post("/api/v1/records/payment-candidates/", {"external_id": "TX-1", "transaction_date": "2026-12-07", "amount": "25.00", "reference": "TX-1", "description": "Fees", "source": "bank-csv"}, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["status"], "pending_review")
