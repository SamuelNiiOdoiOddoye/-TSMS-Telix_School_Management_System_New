from django.test import TestCase

from records.audit import AuditEventService
from tests.factories import create_school


class BackendAuditTests(TestCase):
    def test_audit_chain_verifies_and_detects_tampering(self):
        school = create_school()
        service = AuditEventService()
        first = service.append(school.pk, "admin", "student.created", {"external_id": "STU-1"})
        service.append(school.pk, "admin", "payment.candidate.approved", {"external_id": "TX-1"})
        self.assertEqual(first.previous_hash, "GENESIS")
        self.assertTrue(service.verify(school.pk))
        first.details = {"external_id": "FORGED"}
        first.save(update_fields=["details"])
        self.assertFalse(service.verify(school.pk))
