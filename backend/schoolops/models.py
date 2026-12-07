"""V1 school operations data model; all operational records are tenant-owned."""

from __future__ import annotations

import uuid

from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models
from django.db.models import F, Q, Sum


class TenantModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    school = models.ForeignKey(
        "tenancy.School", on_delete=models.CASCADE, related_name="%(class)ss"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True
        constraints = [
            models.UniqueConstraint(
                fields=("school", "id"),
                name="%(app_label)s_%(class)s_school_id_uniq",
            )
        ]

    def clean(self) -> None:
        super().clean()
        errors = {}
        for field in self._meta.concrete_fields:
            if not isinstance(field, models.ForeignKey) or field.name == "school":
                continue
            related = getattr(self, field.name, None)
            if related is None:
                continue
            related_school_id = getattr(related, "school_id", None)
            if (
                related_school_id is None
                and field.remote_field.model._meta.label == "tenancy.School"
            ):
                related_school_id = related.pk
            if related_school_id is not None and related_school_id != self.school_id:
                errors[field.name] = "Related record must belong to this school."
        if errors:
            raise ValidationError(errors)

    def __str__(self) -> str:
        return str(getattr(self, "name", self.pk))


class SchoolConfiguration(TenantModel):
    legal_name = models.CharField(max_length=180, blank=True)
    timezone = models.CharField(max_length=64, default="UTC")
    currency = models.CharField(max_length=3, default="USD")
    week_starts_on = models.PositiveSmallIntegerField(default=0)

    class Meta(TenantModel.Meta):
        constraints = [
            *TenantModel.Meta.constraints,
            models.UniqueConstraint(fields=("school",), name="schoolops_config_school_uniq"),
            models.CheckConstraint(
                condition=Q(week_starts_on__gte=0, week_starts_on__lte=6),
                name="schoolops_config_weekday_range",
            ),
        ]


class Branch(TenantModel):
    name = models.CharField(max_length=120)
    code = models.CharField(max_length=32)
    address = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta(TenantModel.Meta):
        ordering = ["name"]
        constraints = [
            *TenantModel.Meta.constraints,
            models.UniqueConstraint(fields=("school", "code"), name="schoolops_branch_code_uniq"),
        ]


class Department(TenantModel):
    name = models.CharField(max_length=120)
    code = models.CharField(max_length=32)
    branch = models.ForeignKey(Branch, null=True, blank=True, on_delete=models.PROTECT)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta(TenantModel.Meta):
        ordering = ["name"]
        constraints = [
            *TenantModel.Meta.constraints,
            models.UniqueConstraint(
                fields=("school", "code"), name="schoolops_department_code_uniq"
            ),
        ]


class StaffMember(TenantModel):
    STATUS_CHOICES = (
        ("active", "Active"),
        ("on_leave", "On leave"),
        ("suspended", "Suspended"),
        ("terminated", "Terminated"),
    )
    staff_number = models.CharField(max_length=40)
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=40, blank=True)
    branch = models.ForeignKey(Branch, null=True, blank=True, on_delete=models.PROTECT)
    department = models.ForeignKey(Department, null=True, blank=True, on_delete=models.PROTECT)
    account = models.ForeignKey("accounts.User", null=True, blank=True, on_delete=models.SET_NULL)
    job_title = models.CharField(max_length=120)
    employment_status = models.CharField(max_length=16, choices=STATUS_CHOICES, default="active")
    hired_on = models.DateField()
    terminated_on = models.DateField(null=True, blank=True)

    class Meta(TenantModel.Meta):
        ordering = ["last_name", "first_name"]
        constraints = [
            *TenantModel.Meta.constraints,
            models.UniqueConstraint(
                fields=("school", "staff_number"), name="schoolops_staff_number_uniq"
            ),
            models.CheckConstraint(
                condition=Q(terminated_on__isnull=True) | Q(terminated_on__gte=F("hired_on")),
                name="schoolops_staff_dates_valid",
            ),
        ]


class EmploymentHistory(TenantModel):
    staff = models.ForeignKey(
        StaffMember, on_delete=models.PROTECT, related_name="employment_history"
    )
    status = models.CharField(max_length=16, choices=StaffMember.STATUS_CHOICES)
    job_title = models.CharField(max_length=120)
    effective_from = models.DateField()
    effective_until = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True)

    class Meta(TenantModel.Meta):
        ordering = ["-effective_from"]
        constraints = [
            *TenantModel.Meta.constraints,
            models.CheckConstraint(
                condition=Q(effective_until__isnull=True)
                | Q(effective_until__gte=F("effective_from")),
                name="schoolops_employment_dates_valid",
            ),
        ]


class Student(TenantModel):
    STATUS_CHOICES = (
        ("applicant", "Applicant"),
        ("active", "Active"),
        ("transferred", "Transferred"),
        ("withdrawn", "Withdrawn"),
        ("graduated", "Graduated"),
    )
    SEX_CHOICES = (("female", "Female"), ("male", "Male"), ("unspecified", "Unspecified"))
    admission_number = models.CharField(max_length=40)
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    date_of_birth = models.DateField(null=True, blank=True)
    sex = models.CharField(max_length=12, choices=SEX_CHOICES, default="unspecified")
    branch = models.ForeignKey(Branch, null=True, blank=True, on_delete=models.PROTECT)
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default="applicant")
    admitted_on = models.DateField(null=True, blank=True)
    withdrawn_on = models.DateField(null=True, blank=True)

    class Meta(TenantModel.Meta):
        ordering = ["last_name", "first_name"]
        indexes = [models.Index(fields=("school", "status"), name="schoolops_student_status_idx")]
        constraints = [
            *TenantModel.Meta.constraints,
            models.UniqueConstraint(
                fields=("school", "admission_number"), name="schoolops_admission_no_uniq"
            ),
            models.CheckConstraint(
                condition=Q(withdrawn_on__isnull=True)
                | Q(admitted_on__isnull=True)
                | Q(withdrawn_on__gte=F("admitted_on")),
                name="schoolops_student_dates_valid",
            ),
        ]


class Admission(TenantModel):
    STATUS_CHOICES = (
        ("submitted", "Submitted"),
        ("under_review", "Under review"),
        ("accepted", "Accepted"),
        ("rejected", "Rejected"),
        ("withdrawn", "Withdrawn"),
    )
    application_number = models.CharField(max_length=40)
    applicant_first_name = models.CharField(max_length=100)
    applicant_last_name = models.CharField(max_length=100)
    date_of_birth = models.DateField(null=True, blank=True)
    branch = models.ForeignKey(Branch, null=True, blank=True, on_delete=models.PROTECT)
    student = models.ForeignKey(Student, null=True, blank=True, on_delete=models.PROTECT)
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default="submitted")
    applied_on = models.DateField()
    decided_on = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True)

    class Meta(TenantModel.Meta):
        ordering = ["-applied_on"]
        constraints = [
            *TenantModel.Meta.constraints,
            models.UniqueConstraint(
                fields=("school", "application_number"), name="schoolops_application_no_uniq"
            ),
            models.CheckConstraint(
                condition=Q(decided_on__isnull=True) | Q(decided_on__gte=F("applied_on")),
                name="schoolops_admission_dates_valid",
            ),
        ]


class StudentStatusHistory(TenantModel):
    student = models.ForeignKey(Student, on_delete=models.PROTECT, related_name="status_history")
    status = models.CharField(max_length=16, choices=Student.STATUS_CHOICES)
    effective_at = models.DateTimeField()
    changed_by = models.ForeignKey(
        "accounts.User", null=True, blank=True, on_delete=models.SET_NULL
    )
    notes = models.TextField(blank=True)

    class Meta(TenantModel.Meta):
        ordering = ["-effective_at"]
        indexes = [
            models.Index(
                fields=("school", "student", "-effective_at"), name="schoolops_status_hist_idx"
            )
        ]


class AcademicYear(TenantModel):
    name = models.CharField(max_length=80)
    starts_on = models.DateField()
    ends_on = models.DateField()
    is_current = models.BooleanField(default=False)

    class Meta(TenantModel.Meta):
        ordering = ["-starts_on"]
        constraints = [
            *TenantModel.Meta.constraints,
            models.UniqueConstraint(fields=("school", "name"), name="schoolops_year_name_uniq"),
            models.CheckConstraint(
                condition=Q(ends_on__gte=F("starts_on")), name="schoolops_year_dates_valid"
            ),
        ]


class Term(TenantModel):
    academic_year = models.ForeignKey(AcademicYear, on_delete=models.PROTECT)
    name = models.CharField(max_length=80)
    starts_on = models.DateField()
    ends_on = models.DateField()

    class Meta(TenantModel.Meta):
        ordering = ["starts_on"]
        constraints = [
            *TenantModel.Meta.constraints,
            models.UniqueConstraint(
                fields=("school", "academic_year", "name"), name="schoolops_term_name_uniq"
            ),
            models.CheckConstraint(
                condition=Q(ends_on__gte=F("starts_on")), name="schoolops_term_dates_valid"
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if self.academic_year_id and (
            self.starts_on < self.academic_year.starts_on
            or self.ends_on > self.academic_year.ends_on
        ):
            raise ValidationError({"starts_on": "Term dates must fall within the academic year."})


class ClassGroup(TenantModel):
    name = models.CharField(max_length=80)
    code = models.CharField(max_length=32)
    branch = models.ForeignKey(Branch, null=True, blank=True, on_delete=models.PROTECT)
    academic_year = models.ForeignKey(AcademicYear, on_delete=models.PROTECT)
    class_teacher = models.ForeignKey(StaffMember, null=True, blank=True, on_delete=models.PROTECT)

    class Meta(TenantModel.Meta):
        ordering = ["name"]
        constraints = [
            *TenantModel.Meta.constraints,
            models.UniqueConstraint(fields=("school", "code"), name="schoolops_class_code_uniq"),
        ]

    def clean(self) -> None:
        super().clean()
        if self.class_teacher_id and self.class_teacher.employment_status != "active":
            raise ValidationError(
                {"class_teacher": "Class teacher must be an active staff member."}
            )


class Subject(TenantModel):
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=32)
    description = models.TextField(blank=True)

    class Meta(TenantModel.Meta):
        ordering = ["name"]
        constraints = [
            *TenantModel.Meta.constraints,
            models.UniqueConstraint(fields=("school", "code"), name="schoolops_subject_code_uniq"),
        ]


class TeachingAssignment(TenantModel):
    staff = models.ForeignKey(StaffMember, on_delete=models.PROTECT)
    class_group = models.ForeignKey(ClassGroup, on_delete=models.PROTECT)
    subject = models.ForeignKey(Subject, on_delete=models.PROTECT)
    term = models.ForeignKey(Term, on_delete=models.PROTECT)

    class Meta(TenantModel.Meta):
        constraints = [
            *TenantModel.Meta.constraints,
            models.UniqueConstraint(
                fields=("school", "staff", "class_group", "subject", "term"),
                name="schoolops_teaching_assign_uniq",
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if (
            self.term_id
            and self.class_group_id
            and self.term.academic_year_id != self.class_group.academic_year_id
        ):
            raise ValidationError({"term": "Teaching term must belong to the class academic year."})


class Enrollment(TenantModel):
    STATUS_CHOICES = (("active", "Active"), ("completed", "Completed"), ("withdrawn", "Withdrawn"))
    student = models.ForeignKey(Student, on_delete=models.PROTECT, related_name="enrollments")
    class_group = models.ForeignKey(ClassGroup, on_delete=models.PROTECT)
    academic_year = models.ForeignKey(AcademicYear, on_delete=models.PROTECT)
    enrolled_on = models.DateField()
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default="active")

    class Meta(TenantModel.Meta):
        constraints = [
            *TenantModel.Meta.constraints,
            models.UniqueConstraint(
                fields=("school", "student", "academic_year"), name="schoolops_enrollment_uniq"
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if (
            self.academic_year_id
            and self.class_group_id
            and self.academic_year_id != self.class_group.academic_year_id
        ):
            raise ValidationError(
                {"academic_year": "Enrollment year must match the class academic year."}
            )


class AttendanceRecord(TenantModel):
    STATUS_CHOICES = (
        ("present", "Present"),
        ("absent", "Absent"),
        ("late", "Late"),
        ("excused", "Excused"),
    )
    student = models.ForeignKey(Student, on_delete=models.PROTECT, related_name="attendance")
    class_group = models.ForeignKey(ClassGroup, on_delete=models.PROTECT)
    attendance_date = models.DateField()
    status = models.CharField(max_length=12, choices=STATUS_CHOICES)
    marked_by = models.ForeignKey(StaffMember, null=True, blank=True, on_delete=models.PROTECT)
    notes = models.CharField(max_length=240, blank=True)

    class Meta(TenantModel.Meta):
        ordering = ["-attendance_date"]
        indexes = [
            models.Index(
                fields=("school", "class_group", "attendance_date"),
                name="schoolops_attend_class_day_idx",
            )
        ]
        constraints = [
            *TenantModel.Meta.constraints,
            models.UniqueConstraint(
                fields=("school", "student", "class_group", "attendance_date"),
                name="schoolops_attendance_day_uniq",
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if self.student_id and self.class_group_id and self.attendance_date:
            enrolled = Enrollment.objects.filter(
                school_id=self.school_id,
                student_id=self.student_id,
                class_group_id=self.class_group_id,
                enrolled_on__lte=self.attendance_date,
                status__in=["active", "completed"],
            ).exists()
            if not enrolled:
                raise ValidationError(
                    {"student": "Student must be enrolled in this class on the attendance date."}
                )


class SubjectAttendance(TenantModel):
    enrollment = models.ForeignKey(
        Enrollment, on_delete=models.PROTECT, related_name="subject_attendance"
    )
    teaching_assignment = models.ForeignKey(TeachingAssignment, on_delete=models.PROTECT)
    attendance_date = models.DateField()
    status = models.CharField(max_length=12, choices=AttendanceRecord.STATUS_CHOICES)

    class Meta(TenantModel.Meta):
        ordering = ["-attendance_date"]
        constraints = [
            *TenantModel.Meta.constraints,
            models.UniqueConstraint(
                fields=("school", "enrollment", "teaching_assignment", "attendance_date"),
                name="schoolops_subj_attend_day_uniq",
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if self.enrollment_id and self.teaching_assignment_id:
            assignment = self.teaching_assignment
            if self.enrollment.class_group_id != assignment.class_group_id:
                raise ValidationError(
                    {"teaching_assignment": "Assignment must match the student's class."}
                )
            if self.enrollment.academic_year_id != assignment.term.academic_year_id:
                raise ValidationError(
                    {"teaching_assignment": "Assignment must match the student's academic year."}
                )
            if self.attendance_date and not (
                assignment.term.starts_on <= self.attendance_date <= assignment.term.ends_on
            ):
                raise ValidationError(
                    {"attendance_date": "Date must fall within the assigned term."}
                )


class Assessment(TenantModel):
    TYPE_CHOICES = (("exam", "Exam"), ("quiz", "Quiz"), ("assignment", "Assignment"))
    name = models.CharField(max_length=120)
    assessment_type = models.CharField(max_length=12, choices=TYPE_CHOICES)
    academic_year = models.ForeignKey(AcademicYear, on_delete=models.PROTECT)
    term = models.ForeignKey(Term, on_delete=models.PROTECT)
    class_group = models.ForeignKey(ClassGroup, on_delete=models.PROTECT)
    subject = models.ForeignKey(Subject, on_delete=models.PROTECT)
    scheduled_on = models.DateField(null=True, blank=True)
    maximum_score = models.DecimalField(max_digits=9, decimal_places=2)

    class Meta(TenantModel.Meta):
        ordering = ["-scheduled_on", "name"]
        constraints = [
            *TenantModel.Meta.constraints,
            models.CheckConstraint(
                condition=Q(maximum_score__gt=0), name="schoolops_assessment_max_positive"
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if (
            self.term_id
            and self.academic_year_id
            and self.term.academic_year_id != self.academic_year_id
        ):
            raise ValidationError({"term": "Assessment term must belong to the academic year."})
        if (
            self.class_group_id
            and self.academic_year_id
            and self.class_group.academic_year_id != self.academic_year_id
        ):
            raise ValidationError({"class_group": "Class must belong to the academic year."})


class AssessmentResult(TenantModel):
    assessment = models.ForeignKey(Assessment, on_delete=models.PROTECT, related_name="results")
    student = models.ForeignKey(
        Student, on_delete=models.PROTECT, related_name="assessment_results"
    )
    score = models.DecimalField(max_digits=9, decimal_places=2)
    grade = models.CharField(max_length=12, blank=True)
    remarks = models.CharField(max_length=240, blank=True)

    class Meta(TenantModel.Meta):
        constraints = [
            *TenantModel.Meta.constraints,
            models.UniqueConstraint(
                fields=("school", "assessment", "student"), name="schoolops_result_uniq"
            ),
            models.CheckConstraint(condition=Q(score__gte=0), name="schoolops_result_score_nonneg"),
        ]

    def clean(self) -> None:
        super().clean()
        if self.assessment_id and self.score > self.assessment.maximum_score:
            raise ValidationError({"score": "Score cannot exceed the assessment maximum."})
        if (
            self.assessment_id
            and self.student_id
            and not Enrollment.objects.filter(
                school_id=self.school_id,
                student_id=self.student_id,
                class_group_id=self.assessment.class_group_id,
                academic_year_id=self.assessment.academic_year_id,
            ).exists()
        ):
            raise ValidationError(
                {"student": "Student must be enrolled in the assessment's class and year."}
            )


class FeeStructure(TenantModel):
    code = models.CharField(max_length=32)
    name = models.CharField(max_length=120)
    academic_year = models.ForeignKey(AcademicYear, on_delete=models.PROTECT)
    class_group = models.ForeignKey(ClassGroup, null=True, blank=True, on_delete=models.PROTECT)
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    due_on = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta(TenantModel.Meta):
        ordering = ["name"]
        constraints = [
            *TenantModel.Meta.constraints,
            models.UniqueConstraint(fields=("school", "code"), name="schoolops_fee_code_uniq"),
            models.CheckConstraint(condition=Q(amount__gt=0), name="schoolops_fee_amount_positive"),
        ]

    def clean(self) -> None:
        super().clean()
        if (
            self.class_group_id
            and self.academic_year_id
            and self.class_group.academic_year_id != self.academic_year_id
        ):
            raise ValidationError({"class_group": "Class must belong to the fee academic year."})


class StudentCharge(TenantModel):
    student = models.ForeignKey(Student, on_delete=models.PROTECT, related_name="charges")
    fee_structure = models.ForeignKey(FeeStructure, null=True, blank=True, on_delete=models.PROTECT)
    description = models.CharField(max_length=160)
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    due_on = models.DateField(null=True, blank=True)
    reference = models.CharField(max_length=64, blank=True)

    class Meta(TenantModel.Meta):
        ordering = ["due_on", "created_at"]
        constraints = [
            *TenantModel.Meta.constraints,
            models.CheckConstraint(
                condition=Q(amount__gt=0), name="schoolops_charge_amount_positive"
            ),
        ]


class FeePayment(TenantModel):
    STATUS_CHOICES = (("pending", "Pending"), ("completed", "Completed"), ("reversed", "Reversed"))
    METHOD_CHOICES = (
        ("cash", "Cash"),
        ("bank_transfer", "Bank transfer"),
        ("card", "Card"),
        ("mobile_money", "Mobile money"),
        ("other", "Other"),
    )
    student = models.ForeignKey(Student, on_delete=models.PROTECT, related_name="payments")
    receipt_number = models.CharField(max_length=48)
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    paid_at = models.DateTimeField()
    method = models.CharField(max_length=16, choices=METHOD_CHOICES)
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default="completed")
    external_reference = models.CharField(max_length=100, blank=True)

    class Meta(TenantModel.Meta):
        ordering = ["-paid_at"]
        indexes = [
            models.Index(
                fields=("school", "student", "-paid_at"), name="schoolops_payment_stmt_idx"
            )
        ]
        constraints = [
            *TenantModel.Meta.constraints,
            models.UniqueConstraint(
                fields=("school", "receipt_number"), name="schoolops_receipt_no_uniq"
            ),
            models.CheckConstraint(
                condition=Q(amount__gt=0), name="schoolops_payment_amount_positive"
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if self.pk:
            allocated = (
                PaymentAllocation.objects.filter(
                    school_id=self.school_id, payment_id=self.pk
                ).aggregate(total=Sum("amount"))["total"]
                or 0
            )
            if allocated > self.amount:
                raise ValidationError({"amount": "Payment cannot be lower than allocated amounts."})


class StatementUpload(TenantModel):
    """Private-storage metadata for a bank or mobile-money statement."""

    PROVIDER_CHOICES = (("bank", "Bank"), ("mobile_money", "Mobile money"))
    STATUS_CHOICES = (("uploaded", "Uploaded"), ("extracted", "Extracted"))

    provider = models.CharField(max_length=16, choices=PROVIDER_CHOICES)
    original_filename = models.CharField(max_length=180)
    storage_key = models.CharField(max_length=512)
    media_type = models.CharField(max_length=120)
    size_bytes = models.PositiveBigIntegerField()
    sha256 = models.CharField(
        max_length=64,
        validators=[
            RegexValidator(
                regex=r"^[a-fA-F0-9]{64}$", message="Checksum must be a SHA-256 hex digest."
            )
        ],
    )
    uploaded_by = models.ForeignKey(
        "accounts.User", null=True, blank=True, on_delete=models.SET_NULL
    )
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default="uploaded")

    class Meta(TenantModel.Meta):
        ordering = ["-created_at"]
        constraints = [
            *TenantModel.Meta.constraints,
            models.UniqueConstraint(
                fields=("school", "storage_key"), name="schoolops_statement_storage_uniq"
            ),
            models.CheckConstraint(
                condition=Q(size_bytes__gt=0) & Q(size_bytes__lte=26214400),
                name="schoolops_statement_size_range",
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if self.size_bytes and self.size_bytes > 25 * 1024 * 1024:
            raise ValidationError({"size_bytes": "Statement files must not exceed 25 MiB."})
        if (
            self.storage_key.startswith(("/", "\\"))
            or "\\" in self.storage_key
            or not self.storage_key.startswith("private/")
            or any(part in {"", ".", ".."} for part in self.storage_key.split("/"))
        ):
            raise ValidationError(
                {"storage_key": "Storage key must be a private relative key without traversal."}
            )
        if "/" in self.original_filename or "\\" in self.original_filename:
            raise ValidationError({"original_filename": "Provide a filename, not a path."})


class StatementTransaction(TenantModel):
    """A normalized statement row held for explicit review and approval."""

    STATUS_CHOICES = (
        ("matched", "Matched"),
        ("unmatched", "Unmatched"),
        ("ambiguous", "Ambiguous"),
        ("duplicate", "Duplicate"),
        ("approved", "Approved"),
        ("posted", "Posted"),
        ("rejected", "Rejected"),
    )

    statement = models.ForeignKey(
        StatementUpload, on_delete=models.PROTECT, related_name="transactions"
    )
    source_reference = models.CharField(max_length=100)
    normalized_reference = models.CharField(max_length=100, db_index=True)
    description = models.CharField(max_length=500, blank=True)
    normalized_description = models.CharField(max_length=500, blank=True)
    student_reference = models.CharField(max_length=100, blank=True)
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    currency = models.CharField(max_length=3)
    paid_at = models.DateTimeField()
    matched_student = models.ForeignKey(
        Student, null=True, blank=True, on_delete=models.PROTECT, related_name="statement_matches"
    )
    status = models.CharField(max_length=12, choices=STATUS_CHOICES)
    duplicate_of = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.PROTECT, related_name="duplicates"
    )
    payment = models.OneToOneField(
        FeePayment, null=True, blank=True, on_delete=models.PROTECT, related_name="statement_source"
    )
    reviewed_by = models.ForeignKey(
        "accounts.User",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="reviewed_statement_transactions",
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    approved_by = models.ForeignKey(
        "accounts.User",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="approved_statement_transactions",
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    posted_at = models.DateTimeField(null=True, blank=True)

    class Meta(TenantModel.Meta):
        ordering = ["created_at"]
        indexes = [
            models.Index(
                fields=("school", "statement", "status"), name="schoolops_stmt_txn_status_idx"
            ),
            models.Index(
                fields=("school", "normalized_reference"),
                name="schoolops_stmt_txn_ref_idx",
            ),
        ]
        constraints = [
            *TenantModel.Meta.constraints,
            models.CheckConstraint(
                condition=Q(amount__gt=0), name="schoolops_stmt_txn_amount_positive"
            ),
            models.UniqueConstraint(
                fields=("school", "payment"),
                condition=Q(payment__isnull=False),
                name="schoolops_stmt_txn_payment_uniq",
            ),
            models.CheckConstraint(
                condition=~Q(status__in=("approved", "posted"))
                | (Q(reviewed_by__isnull=False) & Q(reviewed_at__isnull=False)),
                name="schoolops_stmt_txn_review_required",
            ),
            models.CheckConstraint(
                condition=~Q(status__in=("approved", "posted"))
                | (Q(approved_by__isnull=False) & Q(approved_at__isnull=False)),
                name="schoolops_stmt_txn_approval_required",
            ),
            models.CheckConstraint(
                condition=(
                    Q(status="posted", payment__isnull=False, posted_at__isnull=False)
                    | (~Q(status="posted") & Q(payment__isnull=True, posted_at__isnull=True))
                ),
                name="schoolops_stmt_txn_post_consistent",
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if self.statement_id and self.statement.status != "extracted":
            raise ValidationError({"statement": "Transactions require an extracted statement."})
        if self.payment_id and self.payment.student_id != self.matched_student_id:
            raise ValidationError({"payment": "Payment must belong to the matched student."})
        if self.status in {"approved", "posted"} and not self.reviewed_at:
            raise ValidationError({"status": "Approval requires a completed manual review."})
        if self.status in {"approved", "posted"} and (
            not self.approved_by_id or not self.approved_at
        ):
            raise ValidationError({"status": "Approved transactions require an approver and time."})
        if self.status == "posted" and (not self.payment_id or not self.posted_at):
            raise ValidationError(
                {"status": "Posted transactions require a payment and post time."}
            )
        if self.status != "posted" and (self.payment_id or self.posted_at):
            raise ValidationError({"status": "Only posted transactions can have a payment."})


class PaymentAllocation(TenantModel):
    payment = models.ForeignKey(FeePayment, on_delete=models.PROTECT, related_name="allocations")
    charge = models.ForeignKey(StudentCharge, on_delete=models.PROTECT, related_name="allocations")
    amount = models.DecimalField(max_digits=14, decimal_places=2)

    class Meta(TenantModel.Meta):
        constraints = [
            *TenantModel.Meta.constraints,
            models.UniqueConstraint(
                fields=("school", "payment", "charge"), name="schoolops_payment_charge_uniq"
            ),
            models.CheckConstraint(
                condition=Q(amount__gt=0), name="schoolops_allocation_amount_positive"
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if self.payment_id and self.charge_id and self.payment.student_id != self.charge.student_id:
            raise ValidationError({"charge": "Payment and charge must belong to the same student."})


class FeeRefund(TenantModel):
    STATUS_CHOICES = (("pending", "Pending"), ("completed", "Completed"), ("reversed", "Reversed"))
    payment = models.ForeignKey(FeePayment, on_delete=models.PROTECT, related_name="refunds")
    refund_number = models.CharField(max_length=48)
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    refunded_at = models.DateTimeField()
    reason = models.CharField(max_length=240)
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default="completed")

    class Meta(TenantModel.Meta):
        ordering = ["-refunded_at"]
        constraints = [
            *TenantModel.Meta.constraints,
            models.UniqueConstraint(
                fields=("school", "refund_number"), name="schoolops_refund_no_uniq"
            ),
            models.CheckConstraint(
                condition=Q(amount__gt=0), name="schoolops_refund_amount_positive"
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if self.payment_id:
            other_refunds = (
                FeeRefund.objects.filter(
                    school_id=self.school_id, payment_id=self.payment_id, status="completed"
                )
                .exclude(pk=self.pk)
                .aggregate(total=Sum("amount"))["total"]
                or 0
            )
            if self.status == "completed" and other_refunds + self.amount > self.payment.amount:
                raise ValidationError({"amount": "Refund total cannot exceed the payment amount."})


class RefundAllocation(TenantModel):
    refund = models.ForeignKey(FeeRefund, on_delete=models.PROTECT, related_name="allocations")
    charge = models.ForeignKey(StudentCharge, on_delete=models.PROTECT, related_name="refunds")
    amount = models.DecimalField(max_digits=14, decimal_places=2)

    class Meta(TenantModel.Meta):
        constraints = [
            *TenantModel.Meta.constraints,
            models.UniqueConstraint(
                fields=("school", "refund", "charge"), name="schoolops_refund_charge_uniq"
            ),
            models.CheckConstraint(
                condition=Q(amount__gt=0), name="schoolops_refund_alloc_positive"
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if self.refund_id and self.charge_id:
            if self.refund.payment.student_id != self.charge.student_id:
                raise ValidationError(
                    {"charge": "Refund and charge must belong to the same student."}
                )


class SecureDocument(TenantModel):
    """Metadata only; bytes stay in a private storage service, never in the API."""

    OWNER_TYPES = (
        ("student", "Student"),
        ("staff_member", "Staff member"),
        ("admission", "Admission"),
        ("class_group", "Class group"),
    )
    owner_type = models.CharField(max_length=20, choices=OWNER_TYPES)
    owner_id = models.UUIDField()
    display_name = models.CharField(max_length=180)
    storage_key = models.CharField(max_length=512)
    media_type = models.CharField(max_length=120)
    size_bytes = models.PositiveBigIntegerField()
    sha256 = models.CharField(
        max_length=64,
        validators=[
            RegexValidator(
                regex=r"^[a-fA-F0-9]{64}$", message="Checksum must be a SHA-256 hex digest."
            )
        ],
    )
    uploaded_by = models.ForeignKey(
        "accounts.User", null=True, blank=True, on_delete=models.SET_NULL
    )
    classification = models.CharField(max_length=32, default="confidential")

    class Meta(TenantModel.Meta):
        indexes = [
            models.Index(
                fields=("school", "owner_type", "owner_id"), name="schoolops_doc_owner_idx"
            )
        ]
        constraints = [
            *TenantModel.Meta.constraints,
            models.UniqueConstraint(
                fields=("school", "storage_key"), name="schoolops_document_key_uniq"
            ),
            models.CheckConstraint(
                condition=Q(size_bytes__gt=0), name="schoolops_document_size_positive"
            ),
        ]

    def clean(self) -> None:
        super().clean()
        model = {
            "student": Student,
            "staff_member": StaffMember,
            "admission": Admission,
            "class_group": ClassGroup,
        }.get(self.owner_type)
        if (
            model
            and self.owner_id
            and not model.objects.filter(pk=self.owner_id, school_id=self.school_id).exists()
        ):
            raise ValidationError({"owner_id": "Document owner was not found in this school."})
        if self.storage_key.startswith(("/", "\\")) or "\\" in self.storage_key:
            raise ValidationError({"storage_key": "Storage key must be a relative private key."})
        if any(part == ".." for part in self.storage_key.split("/")):
            raise ValidationError(
                {"storage_key": "Storage key cannot traverse parent directories."}
            )


class AuditRecord(models.Model):
    """Append-only audit event. Updates/deletes are also rejected by PostgreSQL."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    school = models.ForeignKey("tenancy.School", on_delete=models.PROTECT)
    actor = models.ForeignKey("accounts.User", null=True, blank=True, on_delete=models.PROTECT)
    event_type = models.CharField(max_length=100)
    object_type = models.CharField(max_length=120)
    object_id = models.UUIDField(null=True, blank=True)
    before = models.JSONField(null=True, blank=True)
    after = models.JSONField(null=True, blank=True)
    request_id = models.CharField(max_length=100, blank=True)
    occurred_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-occurred_at"]
        indexes = [
            models.Index(fields=("school", "-occurred_at"), name="schoolops_audit_timeline_idx")
        ]
        constraints = [
            models.UniqueConstraint(fields=("school", "id"), name="schoolops_audit_school_id_uniq")
        ]

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise ValidationError("Audit records are append-only.")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("Audit records are append-only.")


class RegisteredDevice(TenantModel):
    STATUS_CHOICES = (("active", "Active"), ("revoked", "Revoked"))
    device_id = models.CharField(max_length=120)
    label = models.CharField(max_length=120)
    public_key = models.TextField()
    owner = models.ForeignKey("accounts.User", on_delete=models.PROTECT)
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default="active")
    last_seen_at = models.DateTimeField(null=True, blank=True)

    class Meta(TenantModel.Meta):
        constraints = [
            *TenantModel.Meta.constraints,
            models.UniqueConstraint(
                fields=("school", "device_id"), name="schoolops_device_id_uniq"
            ),
        ]


class OfflineAuthorization(TenantModel):
    device = models.ForeignKey(
        RegisteredDevice, on_delete=models.PROTECT, related_name="authorizations"
    )
    token_hash = models.CharField(max_length=64, unique=True, editable=False)
    scopes = models.JSONField(default=list)
    expires_at = models.DateTimeField()
    revoked_at = models.DateTimeField(null=True, blank=True)
    issued_by = models.ForeignKey("accounts.User", on_delete=models.PROTECT)

    class Meta(TenantModel.Meta):
        indexes = [
            models.Index(
                fields=("school", "device", "expires_at"), name="schoolops_offline_exp_idx"
            )
        ]


class BackupRecord(TenantModel):
    STATUS_CHOICES = (("running", "Running"), ("completed", "Completed"), ("failed", "Failed"))
    backup_key = models.CharField(max_length=512)
    started_at = models.DateTimeField()
    completed_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=12, choices=STATUS_CHOICES)
    size_bytes = models.PositiveBigIntegerField(null=True, blank=True)
    sha256 = models.CharField(
        max_length=64,
        blank=True,
        validators=[
            RegexValidator(
                regex=r"^[a-fA-F0-9]{64}$", message="Checksum must be a SHA-256 hex digest."
            )
        ],
    )
    retention_until = models.DateTimeField(null=True, blank=True)

    class Meta(TenantModel.Meta):
        ordering = ["-started_at"]
        constraints = [
            *TenantModel.Meta.constraints,
            models.UniqueConstraint(
                fields=("school", "backup_key"), name="schoolops_backup_key_uniq"
            ),
            models.CheckConstraint(
                condition=Q(completed_at__isnull=True) | Q(completed_at__gte=F("started_at")),
                name="schoolops_backup_dates_valid",
            ),
            models.CheckConstraint(
                condition=Q(status="running", completed_at__isnull=True)
                | Q(status__in=("completed", "failed"), completed_at__isnull=False),
                name="schoolops_backup_status_valid",
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if self.status == "completed" and (
            self.completed_at is None or self.size_bytes is None or not self.sha256
        ):
            raise ValidationError(
                "Completed backups require completion time, size, and a checksum."
            )
