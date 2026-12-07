"""Initial tenant-owned school record models."""

from __future__ import annotations

import uuid
from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models


class TenantRecord(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    school = models.ForeignKey("tenancy.School", on_delete=models.PROTECT)
    external_id = models.CharField(max_length=80)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class Student(TenantRecord):
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    status = models.CharField(max_length=20, default="active")

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["school", "external_id"], name="uniq_student_external_id"
            )
        ]


class Teacher(TenantRecord):
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    email = models.EmailField(blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["school", "external_id"], name="uniq_teacher_external_id"
            )
        ]


class Subject(TenantRecord):
    name = models.CharField(max_length=150)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["school", "external_id"], name="uniq_subject_external_id"
            )
        ]


class Enrollment(TenantRecord):
    student = models.ForeignKey(Student, on_delete=models.PROTECT, related_name="enrollments")
    class_name = models.CharField(max_length=120)
    starts_on = models.DateField()
    ends_on = models.DateField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["school", "external_id"], name="uniq_enrollment_external_id"
            )
        ]


class Payment(TenantRecord):
    student = models.ForeignKey(Student, on_delete=models.PROTECT, related_name="payments")
    payment_date = models.DateField()
    amount = models.DecimalField(
        max_digits=12, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))]
    )
    reference = models.CharField(max_length=120, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["school", "external_id"], name="uniq_payment_external_id"
            )
        ]


class Attendance(TenantRecord):
    student = models.ForeignKey(Student, on_delete=models.PROTECT, related_name="attendance")
    attendance_date = models.DateField()
    subject = models.ForeignKey(Subject, null=True, blank=True, on_delete=models.PROTECT)
    session_id = models.CharField(max_length=80, blank=True)
    status = models.CharField(max_length=20)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["school", "external_id"], name="uniq_attendance_external_id"
            ),
            models.UniqueConstraint(
                fields=["school", "student", "attendance_date", "subject", "session_id"],
                name="uniq_attendance_session",
            ),
        ]


class AcademicYear(TenantRecord):
    label = models.CharField(max_length=80)
    starts_on = models.DateField()
    ends_on = models.DateField()
    is_active = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["school", "external_id"], name="uniq_academic_year_external_id"
            )
        ]


class Term(TenantRecord):
    academic_year = models.ForeignKey(AcademicYear, on_delete=models.PROTECT, related_name="terms")
    label = models.CharField(max_length=80)
    starts_on = models.DateField()
    ends_on = models.DateField()

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["school", "external_id"], name="uniq_term_external_id")
        ]


class SchoolClass(TenantRecord):
    name = models.CharField(max_length=120)
    academic_year = models.ForeignKey(
        AcademicYear, on_delete=models.PROTECT, related_name="classes"
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["school", "external_id"], name="uniq_class_external_id")
        ]


class Assessment(TenantRecord):
    student = models.ForeignKey(Student, on_delete=models.PROTECT, related_name="assessments")
    subject = models.ForeignKey(Subject, on_delete=models.PROTECT, related_name="assessments")
    term = models.ForeignKey(Term, on_delete=models.PROTECT, related_name="assessments")
    component = models.CharField(max_length=100)
    score = models.DecimalField(max_digits=7, decimal_places=2, validators=[MinValueValidator(0)])
    max_score = models.DecimalField(
        max_digits=7, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))]
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["school", "external_id"], name="uniq_assessment_external_id"
            )
        ]


class Expense(TenantRecord):
    expense_date = models.DateField()
    category = models.CharField(max_length=100)
    description = models.CharField(max_length=240)
    amount = models.DecimalField(
        max_digits=12, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))]
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["school", "external_id"], name="uniq_expense_external_id"
            )
        ]


class PaymentCandidate(TenantRecord):
    PENDING = "pending_review"
    APPROVED = "approved"
    REJECTED = "rejected"
    STATUS_CHOICES = ((PENDING, "Pending review"), (APPROVED, "Approved"), (REJECTED, "Rejected"))

    transaction_date = models.DateField()
    amount = models.DecimalField(
        max_digits=12, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))]
    )
    reference = models.CharField(max_length=120)
    description = models.CharField(max_length=240, blank=True)
    source = models.CharField(max_length=80)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=PENDING)
    matched_student = models.ForeignKey(
        Student, null=True, blank=True, on_delete=models.PROTECT, related_name="payment_candidates"
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["school", "external_id"], name="uniq_payment_candidate_external_id"
            )
        ]


class AuditEvent(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    school = models.ForeignKey(
        "tenancy.School", on_delete=models.PROTECT, related_name="audit_events"
    )
    actor_id = models.CharField(max_length=120)
    action = models.CharField(max_length=160)
    details = models.JSONField(default=dict)
    previous_hash = models.CharField(max_length=64)
    event_hash = models.CharField(max_length=64, unique=True)
    occurred_at = models.DateTimeField(auto_now_add=True)
