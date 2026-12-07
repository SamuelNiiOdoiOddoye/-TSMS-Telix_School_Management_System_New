from datetime import timedelta
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import DatabaseError, transaction
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import ACCESS_STAFF
from schoolops.models import (
    Admission,
    AuditRecord,
    Branch,
    FeePayment,
    SecureDocument,
    Student,
    StudentCharge,
    SchoolConfiguration,
    StatementTransaction,
)
from schoolops.services import validate_offline_authorization
from schoolops.services import record_backup
from tenancy.context import set_current_tenant
from tests.factories import create_profile, create_school, create_user


class SchoolOperationsApiTests(TestCase):
    def setUp(self):
        self.school = create_school()
        set_current_tenant(self.school.pk)
        self.profile = create_profile(
            self.school,
            permissions=[
                "school.view",
                "school.manage",
                "students.view",
                "students.manage",
                "admissions.view",
                "admissions.manage",
                "staff.view",
                "staff.manage",
                "finance.view",
                "finance.manage",
                "audit.view",
                "documents.view",
                "documents.manage",
                "devices.view",
                "devices.manage",
                "backups.view",
            ],
        )
        self.user = create_user(self.school, self.profile)
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    def test_branch_api_scopes_tenant_and_audits_changes(self):
        set_current_tenant(self.school.pk)
        other_school = create_school(name="South School")
        set_current_tenant(self.school.pk)
        Branch.objects.create(school=self.school, name="North", code="N")
        Branch.objects.create(school=other_school, name="South", code="S")

        response = self.client.get("/api/v1/branches/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual([row["name"] for row in response.json()], ["North"])

        created = self.client.post(
            "/api/v1/branches/",
            {"name": "West", "code": "W", "address": "West campus"},
            format="json",
        )
        self.assertEqual(created.status_code, 201, created.content)
        self.assertEqual(created.json()["code"], "W")
        self.assertEqual(created.json()["school"], str(self.school.pk))
        audit = AuditRecord.objects.get(object_id=created.json()["id"])
        self.assertEqual(audit.actor_id, self.user.pk)
        self.assertEqual(audit.event_type, "school.branch.created")

    def test_api_denies_missing_domain_permission_and_cross_school_relations(self):
        restricted_profile = create_profile(
            self.school,
            name="Student reader",
            category=ACCESS_STAFF,
            permissions=["students.view", "students.manage"],
        )
        restricted_user = create_user(
            self.school,
            restricted_profile,
            email="reader@example.test",
            category=ACCESS_STAFF,
            official_position="teacher",
        )
        restricted_client = APIClient()
        restricted_client.force_authenticate(restricted_user)
        self.assertEqual(restricted_client.get("/api/v1/branches/").status_code, 403)

        other_school = create_school(name="East School")
        other_branch = Branch.objects.create(school=other_school, name="East", code="E")
        response = self.client.post(
            "/api/v1/students/",
            {
                "admission_number": "A-001",
                "first_name": "A",
                "last_name": "Student",
                "branch": str(other_branch.pk),
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("branch", response.json())
        self.assertFalse(Student.objects.filter(admission_number="A-001").exists())

    def test_accepting_admission_creates_student_and_audits_both_records(self):
        admission = Admission.objects.create(
            school=self.school,
            application_number="APP-100",
            applicant_first_name="Amina",
            applicant_last_name="Njeri",
            applied_on=timezone.localdate(),
        )

        response = self.client.post(f"/api/v1/admissions/{admission.pk}/accept/", {}, format="json")
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json()["status"], "accepted")
        self.assertEqual(response.json()["student"], str(Student.objects.get().pk))
        events = set(AuditRecord.objects.values_list("event_type", flat=True))
        self.assertTrue({"admissions.accepted", "students.admitted"} <= events)

    def test_staff_employment_and_student_status_changes_append_history(self):
        created_staff = self.client.post(
            "/api/v1/staff/",
            {
                "staff_number": "EMP-1",
                "first_name": "Talia",
                "last_name": "Teacher",
                "job_title": "Teacher",
                "hired_on": timezone.localdate().isoformat(),
            },
            format="json",
        )
        self.assertEqual(created_staff.status_code, 201, created_staff.content)
        self.assertEqual(self.client.get("/api/v1/employment-history/").status_code, 200)
        self.assertEqual(len(self.client.get("/api/v1/employment-history/").json()), 1)
        changed_staff = self.client.patch(
            f"/api/v1/staff/{created_staff.json()['id']}/",
            {"employment_status": "on_leave"},
            format="json",
        )
        self.assertEqual(changed_staff.status_code, 200, changed_staff.content)
        self.assertEqual(len(self.client.get("/api/v1/employment-history/").json()), 2)

        student = Student.objects.create(
            school=self.school,
            admission_number="ST-STATUS",
            first_name="A",
            last_name="Student",
            status="applicant",
        )
        changed_student = self.client.patch(
            f"/api/v1/students/{student.pk}/",
            {"status": "active"},
            format="json",
        )
        self.assertEqual(changed_student.status_code, 200, changed_student.content)
        history = self.client.get("/api/v1/student-status-history/")
        self.assertEqual(history.status_code, 200)
        self.assertEqual(history.json()[0]["status"], "active")
        self.assertEqual(
            self.client.patch(
                f"/api/v1/students/{student.pk}/",
                {"status": "applicant"},
                format="json",
            ).status_code,
            400,
        )

    def test_payment_allocations_refunds_and_statement_use_decimal_balances(self):
        SchoolConfiguration.objects.create(school=self.school, currency="KES")
        student = Student.objects.create(
            school=self.school,
            admission_number="ST-100",
            first_name="Sam",
            last_name="Student",
            status="active",
        )
        charge = StudentCharge.objects.create(
            school=self.school,
            student=student,
            description="Tuition",
            amount=Decimal("100.00"),
        )
        payment = FeePayment.objects.create(
            school=self.school,
            student=student,
            receipt_number="R-100",
            amount=Decimal("70.00"),
            paid_at=timezone.now(),
            method="cash",
        )
        allocation = self.client.post(
            "/api/v1/payment-allocations/",
            {"payment": str(payment.pk), "charge": str(charge.pk), "amount": "60.00"},
            format="json",
        )
        self.assertEqual(allocation.status_code, 201, allocation.content)
        overpayment = self.client.post(
            "/api/v1/payment-allocations/",
            {"payment": str(payment.pk), "charge": str(charge.pk), "amount": "20.00"},
            format="json",
        )
        self.assertEqual(overpayment.status_code, 400)

        refund = self.client.post(
            "/api/v1/refunds/",
            {
                "payment": str(payment.pk),
                "refund_number": "RF-100",
                "amount": "10.00",
                "refunded_at": timezone.now().isoformat(),
                "reason": "Overpayment adjustment",
            },
            format="json",
        )
        self.assertEqual(refund.status_code, 201, refund.content)
        refund_allocation = self.client.post(
            "/api/v1/refund-allocations/",
            {
                "refund": refund.json()["id"],
                "charge": str(charge.pk),
                "amount": "10.00",
            },
            format="json",
        )
        self.assertEqual(refund_allocation.status_code, 201, refund_allocation.content)

        statement = self.client.get(f"/api/v1/finance/statements/?student_id={student.pk}")
        self.assertEqual(statement.status_code, 200, statement.content)
        self.assertEqual(statement.json()["total_charged"], "100.00")
        self.assertEqual(statement.json()["currency"], "KES")
        self.assertEqual(statement.json()["total_paid"], "70.00")
        self.assertEqual(statement.json()["allocated_paid"], "60.00")
        self.assertEqual(statement.json()["total_refunded"], "10.00")
        self.assertEqual(statement.json()["unallocated_credit"], "10.00")
        self.assertEqual(statement.json()["balance"], "40.00")

    def test_document_metadata_hides_storage_key_and_audit_is_append_only(self):
        student = Student.objects.create(
            school=self.school,
            admission_number="DOC-100",
            first_name="A",
            last_name="Student",
        )
        document = self.client.post(
            "/api/v1/documents/",
            {
                "owner_type": "student",
                "owner_id": str(student.pk),
                "display_name": "Transcript",
                "storage_key": "private/school/transcript",
                "media_type": "application/pdf",
                "size_bytes": 100,
                "sha256": "a" * 64,
            },
            format="json",
        )
        self.assertEqual(document.status_code, 201, document.content)
        self.assertNotIn("storage_key", document.json())
        self.assertEqual(
            SecureDocument.objects.get(pk=document.json()["id"]).storage_key,
            "private/school/transcript",
        )
        self.assertEqual(
            self.client.post("/api/v1/audit-records/", {}, format="json").status_code, 403
        )
        with self.assertRaises(ValidationError):
            AuditRecord.objects.first().delete()
        for operation in (
            lambda: AuditRecord.objects.all().delete(),
            lambda: AuditRecord.objects.all().update(event_type="forged"),
        ):
            with self.assertRaises(DatabaseError):
                with transaction.atomic():
                    operation()

    def test_offline_authorization_is_scoped_short_lived_and_hash_only(self):
        device_response = self.client.post(
            "/api/v1/devices/",
            {
                "device_id": "tablet-1",
                "label": "Classroom tablet",
                "public_key": "public-key-material",
                "owner": str(self.user.pk),
            },
            format="json",
        )
        self.assertEqual(device_response.status_code, 201, device_response.content)
        response = self.client.post(
            "/api/v1/offline-authorizations/issue/",
            {
                "device_id": device_response.json()["id"],
                "expires_at": (timezone.now() + timedelta(days=1)).isoformat(),
                "scopes": ["students.view", "attendance.record"],
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201, response.content)
        token = response.json()["token"]
        record = validate_offline_authorization(
            school_id=self.school.pk,
            token=token,
            required_scope="attendance.record",
        )
        self.assertIsNotNone(record)
        self.assertIsNone(
            validate_offline_authorization(
                school_id=self.school.pk,
                token=token,
                required_scope="finance.manage",
            )
        )
        self.assertNotIn("token_hash", self.client.get("/api/v1/offline-authorizations/").json()[0])
        self.assertNotEqual(record.token_hash, token)
        revoked = self.client.post(
            f"/api/v1/offline-authorizations/{record.pk}/revoke/", {}, format="json"
        )
        self.assertEqual(revoked.status_code, 204)
        self.assertIsNone(
            validate_offline_authorization(
                school_id=self.school.pk,
                token=token,
                required_scope="students.view",
            )
        )

    def test_backup_api_only_exposes_metadata_recorded_by_the_runner(self):
        started = timezone.now()
        backup = record_backup(
            school_id=self.school.pk,
            backup_key="private/backups/school-1",
            started_at=started,
            completed_at=started + timedelta(minutes=5),
            status="completed",
            size_bytes=4096,
            sha256="b" * 64,
        )
        response = self.client.get("/api/v1/backups/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()[0]["id"], str(backup.pk))
        self.assertEqual(response.json()[0]["status"], "completed")
        self.assertNotIn("backup_key", response.json()[0])
        self.assertEqual(self.client.post("/api/v1/backups/", {}, format="json").status_code, 403)


class StatementWorkflowApiTests(TestCase):
    def setUp(self):
        self.school = create_school()
        profile = create_profile(
            self.school,
            permissions=["finance.view", "finance.manage", "audit.view"],
        )
        self.user = create_user(self.school, profile)
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    def create_statement(self, **overrides):
        payload = {
            "provider": "bank",
            "original_filename": "bank-statement.csv",
            "storage_key": "private/statements/bank-1.csv",
            "media_type": "text/csv",
            "size_bytes": 2048,
            "sha256": "c" * 64,
        }
        payload.update(overrides)
        return self.client.post("/api/v1/finance/statement-uploads/", payload, format="json")

    def test_candidate_requires_manual_review_approval_and_explicit_post(self):
        SchoolConfiguration.objects.create(school=self.school, currency="KES")
        student = Student.objects.create(
            school=self.school,
            admission_number="ST-300",
            first_name="Sam",
            last_name="Student",
            status="active",
        )
        uploaded = self.create_statement()
        self.assertEqual(uploaded.status_code, 201, uploaded.content)
        self.assertNotIn("storage_key", uploaded.json())
        statement_id = uploaded.json()["id"]

        extracted = self.client.post(
            f"/api/v1/finance/statement-uploads/{statement_id}/extract/",
            {
                "transactions": [
                    {
                        "reference": "BANK-001",
                        "description": "School fee",
                        "student_reference": "ST 300",
                        "amount": "25.50",
                        "currency": "KES",
                        "paid_at": timezone.now().isoformat(),
                    },
                    {
                        "reference": "BANK-002",
                        "description": "Unidentified payer",
                        "amount": "10.00",
                        "currency": "KES",
                        "paid_at": timezone.now().isoformat(),
                    },
                ]
            },
            format="json",
        )
        self.assertEqual(extracted.status_code, 201, extracted.content)
        candidate, unmatched = extracted.json()
        self.assertEqual(candidate["status"], "matched")
        self.assertEqual(unmatched["status"], "unmatched")
        self.assertEqual(FeePayment.objects.count(), 0)

        candidate_id = candidate["id"]
        candidate_url = f"/api/v1/finance/statement-transactions/{candidate_id}/"
        self.assertEqual(
            self.client.post(candidate_url + "approve/", {}, format="json").status_code, 400
        )
        reviewed = self.client.post(
            candidate_url + "review/",
            {"student_id": str(student.pk)},
            format="json",
        )
        self.assertEqual(reviewed.status_code, 200, reviewed.content)
        self.assertEqual(reviewed.json()["status"], "matched")
        approved = self.client.post(candidate_url + "approve/", {}, format="json")
        self.assertEqual(approved.status_code, 200, approved.content)
        self.assertEqual(approved.json()["status"], "approved")
        self.assertEqual(FeePayment.objects.count(), 0)

        posted = self.client.post(candidate_url + "post/", {}, format="json")
        self.assertEqual(posted.status_code, 200, posted.content)
        self.assertEqual(posted.json()["status"], "posted")
        payment = FeePayment.objects.get()
        self.assertEqual(payment.student_id, student.pk)
        self.assertEqual(payment.amount, Decimal("25.50"))
        self.assertEqual(payment.method, "bank_transfer")
        self.assertEqual(payment.external_reference, "BANK-001")
        self.assertEqual(
            self.client.post(candidate_url + "post/", {}, format="json").status_code, 400
        )
        self.assertEqual(FeePayment.objects.count(), 1)
        self.assertTrue(
            {
                "finance.statement.uploaded",
                "finance.statement.extracted",
                "finance.statement_transaction.reviewed",
                "finance.statement_transaction.approved",
                "finance.statement_transaction.posted",
                "finance.payment.posted_from_statement",
            }
            <= set(AuditRecord.objects.values_list("event_type", flat=True))
        )

    def test_extraction_marks_duplicate_unmatched_and_ambiguous_rows(self):
        first = Student.objects.create(
            school=self.school,
            admission_number="ST-401",
            first_name="Alex",
            last_name="Same",
        )
        Student.objects.create(
            school=self.school,
            admission_number="ST401",
            first_name="Alex",
            last_name="Same",
        )
        Student.objects.create(
            school=self.school,
            admission_number="ST-403",
            first_name="Jordan",
            last_name="Student",
        )
        FeePayment.objects.create(
            school=self.school,
            student=first,
            receipt_number="OLD-001",
            amount=Decimal("3.00"),
            paid_at=timezone.now(),
            method="bank_transfer",
            external_reference="EXIST-1",
        )
        uploaded = self.create_statement(
            storage_key="private/statements/bank-2.csv",
            sha256="d" * 64,
        )
        response = self.client.post(
            f"/api/v1/finance/statement-uploads/{uploaded.json()['id']}/extract/",
            {
                "transactions": [
                    {
                        "reference": "DUP-1",
                        "student_reference": "ST-403",
                        "amount": "1.00",
                        "currency": "USD",
                        "paid_at": timezone.now().isoformat(),
                    },
                    {
                        "reference": "dup1",
                        "student_reference": "ST-403",
                        "amount": "1.00",
                        "currency": "USD",
                        "paid_at": timezone.now().isoformat(),
                    },
                    {
                        "reference": "EXIST-1",
                        "student_reference": "ST-401",
                        "amount": "1.00",
                        "currency": "USD",
                        "paid_at": timezone.now().isoformat(),
                    },
                    {
                        "reference": "AMBIG-1",
                        "student_reference": "ST401",
                        "description": "School fees",
                        "amount": "1.00",
                        "currency": "USD",
                        "paid_at": timezone.now().isoformat(),
                    },
                    {
                        "reference": "NEW-1",
                        "description": "Unknown payer",
                        "amount": "1.00",
                        "currency": "USD",
                        "paid_at": timezone.now().isoformat(),
                    },
                ]
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201, response.content)
        statuses = [transaction["status"] for transaction in response.json()]
        self.assertEqual(statuses, ["matched", "duplicate", "duplicate", "ambiguous", "unmatched"])
        duplicate = StatementTransaction.objects.get(source_reference="dup1")
        self.assertIsNotNone(duplicate.duplicate_of_id)
        self.assertEqual(FeePayment.objects.count(), 1)

    def test_post_rechecks_duplicate_references_before_creating_payment(self):
        student = Student.objects.create(
            school=self.school,
            admission_number="ST-500",
            first_name="Jordan",
            last_name="Student",
        )
        uploaded = self.create_statement(
            storage_key="private/statements/bank-3.csv",
            sha256="f" * 64,
        )
        extracted = self.client.post(
            f"/api/v1/finance/statement-uploads/{uploaded.json()['id']}/extract/",
            {
                "transactions": [
                    {
                        "reference": "LATE-1",
                        "student_reference": "ST-500",
                        "amount": "5.00",
                        "currency": "USD",
                        "paid_at": timezone.now().isoformat(),
                    }
                ]
            },
            format="json",
        )
        self.assertEqual(extracted.status_code, 201, extracted.content)
        candidate_id = extracted.json()[0]["id"]
        candidate_url = f"/api/v1/finance/statement-transactions/{candidate_id}/"
        reviewed = self.client.post(
            candidate_url + "review/",
            {"student_id": str(student.pk)},
            format="json",
        )
        self.assertEqual(reviewed.status_code, 200, reviewed.content)
        approved = self.client.post(candidate_url + "approve/", {}, format="json")
        self.assertEqual(approved.status_code, 200, approved.content)
        FeePayment.objects.create(
            school=self.school,
            student=student,
            receipt_number="LATE-OLD",
            amount=Decimal("5.00"),
            paid_at=timezone.now(),
            method="bank_transfer",
            external_reference="late1",
        )

        response = self.client.post(candidate_url + "post/", {}, format="json")
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json()["status"], "duplicate")
        self.assertEqual(FeePayment.objects.count(), 1)

    def test_statement_metadata_validation_and_tenant_scoping(self):
        invalid = self.create_statement(
            storage_key="private/../outside.csv",
            sha256="e" * 64,
        )
        self.assertEqual(invalid.status_code, 400)
        uploaded = self.create_statement(storage_key="private/statements/strict.csv")
        self.assertEqual(uploaded.status_code, 201, uploaded.content)
        invalid_row = self.client.post(
            f"/api/v1/finance/statement-uploads/{uploaded.json()['id']}/extract/",
            {
                "transactions": [
                    {
                        "reference": "STRICT-1",
                        "amount": "1.234",
                        "currency": "USD",
                        "paid_at": "2026-11-29T11:00:00",
                    }
                ]
            },
            format="json",
        )
        self.assertEqual(invalid_row.status_code, 400)
        currency_mismatch = self.client.post(
            f"/api/v1/finance/statement-uploads/{uploaded.json()['id']}/extract/",
            {
                "transactions": [
                    {
                        "reference": "STRICT-2",
                        "amount": "1.00",
                        "currency": "KES",
                        "paid_at": timezone.now().isoformat(),
                    }
                ]
            },
            format="json",
        )
        self.assertEqual(currency_mismatch.status_code, 400)
        self.assertEqual(StatementTransaction.objects.count(), 0)
        other_school = create_school(name="Other School")
        other_profile = create_profile(
            other_school,
            permissions=["finance.view", "finance.manage"],
        )
        other_user = create_user(
            other_school,
            other_profile,
            email="other@example.test",
        )
        other_client = APIClient()
        other_client.force_authenticate(other_user)
        self.assertEqual(other_client.get("/api/v1/finance/statement-uploads/").status_code, 200)
        self.assertEqual(other_client.get("/api/v1/finance/statement-uploads/").json(), [])
        self.assertEqual(
            other_client.get(
                f"/api/v1/finance/statement-uploads/{uploaded.json()['id']}/"
            ).status_code,
            404,
        )
        self.assertEqual(
            other_client.get("/api/v1/finance/statement-transactions/").json(),
            [],
        )
