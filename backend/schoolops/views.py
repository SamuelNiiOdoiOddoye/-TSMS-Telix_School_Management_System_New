"""Authenticated, tenant-filtered V1 resource APIs."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from accounts.views import TenantAPIView
from schoolops import models
from schoolops.permissions import HasDomainPermission
from schoolops.serializers import SERIALIZERS, StatementReviewSerializer, StatementRowSerializer
from schoolops.services import (
    accept_admission,
    approve_statement_transaction,
    create_refund,
    allocate_payment,
    allocate_refund,
    extract_statement_transactions,
    issue_offline_authorization,
    model_snapshot,
    post_statement_transaction,
    record_audit,
    review_statement_transaction,
    student_statement,
)
from tenancy.context import set_current_tenant


class SchoolOpsViewSet(viewsets.ModelViewSet):
    """Shared tenant scoping, permission boundaries, validation, and audit trail."""

    permission_classes = [IsAuthenticated, HasDomainPermission]
    http_method_names = ["get", "post", "put", "patch", "head", "options"]
    model = None
    permission_domain = ""

    def get_serializer_class(self):
        return SERIALIZERS[self.model.__name__]

    def dispatch(self, request, *args, **kwargs):
        with transaction.atomic():
            return super().dispatch(request, *args, **kwargs)

    def initial(self, request, *args, **kwargs):
        self.perform_authentication(request)
        if request.user.is_authenticated:
            set_current_tenant(request.user.school_id)
        super().initial(request, *args, **kwargs)

    def get_queryset(self):
        return self.model.objects.filter(school_id=self.request.user.school_id)

    def _audit(self, event_type, instance, *, before=None, after=None):
        record_audit(
            school_id=self.request.user.school_id,
            actor=self.request.user,
            event_type=event_type,
            object_type=instance._meta.label_lower,
            object_id=instance.pk,
            before=before,
            after=after,
            request_id=self.request.headers.get("X-Request-ID", ""),
        )

    def perform_create(self, serializer):
        instance = serializer.save(school_id=self.request.user.school_id)
        self._audit(
            f"{self.permission_domain}.{instance._meta.model_name}.created",
            instance,
            after=model_snapshot(instance),
        )

    def perform_update(self, serializer):
        before = model_snapshot(serializer.instance)
        instance = serializer.save()
        self._audit(
            f"{self.permission_domain}.{instance._meta.model_name}.updated",
            instance,
            before=before,
            after=model_snapshot(instance),
        )


class TenantReadOnlyViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [IsAuthenticated, HasDomainPermission]
    model = None
    permission_domain = ""

    def dispatch(self, request, *args, **kwargs):
        with transaction.atomic():
            return super().dispatch(request, *args, **kwargs)

    def get_serializer_class(self):
        return SERIALIZERS[self.model.__name__]

    def initial(self, request, *args, **kwargs):
        self.perform_authentication(request)
        if request.user.is_authenticated:
            set_current_tenant(request.user.school_id)
        super().initial(request, *args, **kwargs)

    def get_queryset(self):
        return self.model.objects.filter(school_id=self.request.user.school_id)


class SchoolConfigurationViewSet(SchoolOpsViewSet):
    model = models.SchoolConfiguration
    permission_domain = "school"


class BranchViewSet(SchoolOpsViewSet):
    model = models.Branch
    permission_domain = "school"


class DepartmentViewSet(SchoolOpsViewSet):
    model = models.Department
    permission_domain = "school"


class StaffMemberViewSet(SchoolOpsViewSet):
    model = models.StaffMember
    permission_domain = "staff"

    def perform_create(self, serializer):
        staff = serializer.save(school_id=self.request.user.school_id)
        self._audit("staff.staffmember.created", staff, after=model_snapshot(staff))
        history = models.EmploymentHistory(
            school_id=self.request.user.school_id,
            staff=staff,
            status=staff.employment_status,
            job_title=staff.job_title,
            effective_from=staff.hired_on,
            effective_until=staff.terminated_on,
            notes="Initial employment record.",
        )
        history.full_clean()
        history.save()
        self._audit("staff.employmenthistory.created", history, after=model_snapshot(history))

    def perform_update(self, serializer):
        staff = serializer.instance
        previous_status = staff.employment_status
        previous_title = staff.job_title
        before = model_snapshot(staff)
        staff = serializer.save()
        self._audit(
            "staff.staffmember.updated",
            staff,
            before=before,
            after=model_snapshot(staff),
        )
        if (previous_status, previous_title) != (staff.employment_status, staff.job_title):
            history = models.EmploymentHistory(
                school_id=self.request.user.school_id,
                staff=staff,
                status=staff.employment_status,
                job_title=staff.job_title,
                effective_from=timezone.localdate(),
                effective_until=staff.terminated_on,
                notes="Employment status or title changed through the API.",
            )
            history.full_clean()
            history.save()
            self._audit("staff.employmenthistory.created", history, after=model_snapshot(history))


class EmploymentHistoryViewSet(SchoolOpsViewSet):
    model = models.EmploymentHistory
    permission_domain = "staff"
    http_method_names = ["get", "head", "options"]


class StudentViewSet(SchoolOpsViewSet):
    model = models.Student
    permission_domain = "students"

    def perform_create(self, serializer):
        student = serializer.save(school_id=self.request.user.school_id)
        self._audit("students.student.created", student, after=model_snapshot(student))
        history = models.StudentStatusHistory(
            school_id=self.request.user.school_id,
            student=student,
            status=student.status,
            effective_at=timezone.now(),
            changed_by=self.request.user,
            notes="Initial student status.",
        )
        history.full_clean()
        history.save()
        self._audit("students.status_recorded", history, after=model_snapshot(history))

    def perform_update(self, serializer):
        student = serializer.instance
        previous_status = student.status
        before = model_snapshot(student)
        if "status" in serializer.validated_data:
            target_status = serializer.validated_data["status"]
            allowed = {
                "applicant": {"active", "withdrawn"},
                "active": {"transferred", "withdrawn", "graduated"},
                "transferred": {"active", "withdrawn"},
                "withdrawn": {"active"},
                "graduated": set(),
            }
            if target_status != previous_status and target_status not in allowed[previous_status]:
                raise ValidationError(
                    {
                        "status": f"Cannot transition a student from {previous_status} to {target_status}."
                    }
                )
            if target_status == "withdrawn" and not serializer.validated_data.get(
                "withdrawn_on", student.withdrawn_on
            ):
                serializer.validated_data["withdrawn_on"] = timezone.localdate()
            elif target_status == "active" and previous_status == "withdrawn":
                serializer.validated_data["withdrawn_on"] = None
        student = serializer.save()
        self._audit(
            "students.student.updated",
            student,
            before=before,
            after=model_snapshot(student),
        )
        if student.status != previous_status:
            history = models.StudentStatusHistory(
                school_id=self.request.user.school_id,
                student=student,
                status=student.status,
                effective_at=timezone.now(),
                changed_by=self.request.user,
                notes="Status changed through the API.",
            )
            history.full_clean()
            history.save()
            self._audit("students.status_recorded", history, after=model_snapshot(history))


class AdmissionViewSet(SchoolOpsViewSet):
    model = models.Admission
    permission_domain = "admissions"

    @action(detail=True, methods=["post"])
    def accept(self, request, pk=None):
        try:
            admission, _student = accept_admission(
                pk, school_id=request.user.school_id, actor=request.user
            )
        except DjangoValidationError as exc:
            raise ValidationError(getattr(exc, "message_dict", exc.messages)) from exc
        return Response(self.get_serializer(admission).data)


class StudentStatusHistoryViewSet(TenantReadOnlyViewSet):
    model = models.StudentStatusHistory
    permission_domain = "students"


class AcademicYearViewSet(SchoolOpsViewSet):
    model = models.AcademicYear
    permission_domain = "academics"


class TermViewSet(SchoolOpsViewSet):
    model = models.Term
    permission_domain = "academics"


class ClassGroupViewSet(SchoolOpsViewSet):
    model = models.ClassGroup
    permission_domain = "academics"


class SubjectViewSet(SchoolOpsViewSet):
    model = models.Subject
    permission_domain = "academics"


class TeachingAssignmentViewSet(SchoolOpsViewSet):
    model = models.TeachingAssignment
    permission_domain = "academics"


class EnrollmentViewSet(SchoolOpsViewSet):
    model = models.Enrollment
    permission_domain = "academics"


class AttendanceRecordViewSet(SchoolOpsViewSet):
    model = models.AttendanceRecord
    permission_domain = "attendance"


class SubjectAttendanceViewSet(SchoolOpsViewSet):
    model = models.SubjectAttendance
    permission_domain = "attendance"


class AssessmentViewSet(SchoolOpsViewSet):
    model = models.Assessment
    permission_domain = "assessments"


class AssessmentResultViewSet(SchoolOpsViewSet):
    model = models.AssessmentResult
    permission_domain = "assessments"


class FeeStructureViewSet(SchoolOpsViewSet):
    model = models.FeeStructure
    permission_domain = "finance"


class StudentChargeViewSet(SchoolOpsViewSet):
    model = models.StudentCharge
    permission_domain = "finance"


class FeePaymentViewSet(SchoolOpsViewSet):
    model = models.FeePayment
    permission_domain = "finance"


class StatementUploadViewSet(SchoolOpsViewSet):
    model = models.StatementUpload
    permission_domain = "finance"
    http_method_names = ["get", "post", "head", "options"]

    def perform_create(self, serializer):
        statement = serializer.save(
            school_id=self.request.user.school_id,
            uploaded_by=self.request.user,
        )
        self._audit(
            "finance.statement.uploaded",
            statement,
            after=model_snapshot(statement),
        )

    @action(detail=True, methods=["post"])
    def extract(self, request, pk=None):
        statement = self.get_object()
        if not isinstance(request.data, dict):
            raise ValidationError({"detail": "Provide extracted transactions in an object."})
        row_serializer = StatementRowSerializer(data=request.data.get("transactions"), many=True)
        row_serializer.is_valid(raise_exception=True)
        try:
            candidates = extract_statement_transactions(
                school_id=request.user.school_id,
                actor=request.user,
                statement_id=statement.pk,
                transactions=row_serializer.validated_data,
            )
        except DjangoValidationError as exc:
            raise ValidationError(getattr(exc, "message_dict", exc.messages)) from exc
        return Response(
            SERIALIZERS["StatementTransaction"](
                candidates, many=True, context=self.get_serializer_context()
            ).data,
            status=status.HTTP_201_CREATED,
        )


class StatementTransactionViewSet(TenantReadOnlyViewSet):
    model = models.StatementTransaction
    permission_domain = "finance"
    http_method_names = ["get", "post", "head", "options"]

    @action(detail=True, methods=["post"])
    def review(self, request, pk=None):
        review_serializer = StatementReviewSerializer(data=request.data)
        review_serializer.is_valid(raise_exception=True)
        review_data = dict(review_serializer.validated_data)
        student_id = review_data.pop("student_id", None)
        try:
            candidate = review_statement_transaction(
                school_id=request.user.school_id,
                actor=request.user,
                transaction_id=self.get_object().pk,
                student_id=student_id,
                **review_data,
            )
        except DjangoValidationError as exc:
            raise ValidationError(getattr(exc, "message_dict", exc.messages)) from exc
        return Response(self.get_serializer(candidate).data)

    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):
        try:
            candidate = approve_statement_transaction(
                school_id=request.user.school_id,
                actor=request.user,
                transaction_id=self.get_object().pk,
            )
        except DjangoValidationError as exc:
            raise ValidationError(getattr(exc, "message_dict", exc.messages)) from exc
        return Response(self.get_serializer(candidate).data)

    @action(detail=True, methods=["post"])
    def post(self, request, pk=None):
        try:
            candidate = post_statement_transaction(
                school_id=request.user.school_id,
                actor=request.user,
                transaction_id=self.get_object().pk,
            )
        except DjangoValidationError as exc:
            raise ValidationError(getattr(exc, "message_dict", exc.messages)) from exc
        return Response(self.get_serializer(candidate).data)


class PaymentAllocationViewSet(SchoolOpsViewSet):
    model = models.PaymentAllocation
    permission_domain = "finance"

    @transaction.atomic
    def perform_create(self, serializer):
        attrs = serializer.validated_data
        try:
            instance = allocate_payment(
                school_id=self.request.user.school_id,
                actor=self.request.user,
                payment_id=attrs["payment"].pk,
                charge_id=attrs["charge"].pk,
                amount=attrs["amount"],
            )
        except DjangoValidationError as exc:
            raise ValidationError(getattr(exc, "message_dict", exc.messages)) from exc
        serializer.instance = instance


class FeeRefundViewSet(SchoolOpsViewSet):
    model = models.FeeRefund
    permission_domain = "finance"

    def perform_create(self, serializer):
        attrs = serializer.validated_data
        try:
            serializer.instance = create_refund(
                school_id=self.request.user.school_id,
                actor=self.request.user,
                payment_id=attrs["payment"].pk,
                refund_number=attrs["refund_number"],
                amount=attrs["amount"],
                refunded_at=attrs["refunded_at"],
                reason=attrs["reason"],
            )
        except DjangoValidationError as exc:
            raise ValidationError(getattr(exc, "message_dict", exc.messages)) from exc


class RefundAllocationViewSet(SchoolOpsViewSet):
    model = models.RefundAllocation
    permission_domain = "finance"

    @transaction.atomic
    def perform_create(self, serializer):
        attrs = serializer.validated_data
        try:
            instance = allocate_refund(
                school_id=self.request.user.school_id,
                actor=self.request.user,
                refund_id=attrs["refund"].pk,
                charge_id=attrs["charge"].pk,
                amount=attrs["amount"],
            )
        except DjangoValidationError as exc:
            raise ValidationError(getattr(exc, "message_dict", exc.messages)) from exc
        serializer.instance = instance


class SecureDocumentViewSet(SchoolOpsViewSet):
    model = models.SecureDocument
    permission_domain = "documents"


class RegisteredDeviceViewSet(SchoolOpsViewSet):
    model = models.RegisteredDevice
    permission_domain = "devices"

    def perform_create(self, serializer):
        if serializer.validated_data.get("owner") != self.request.user:
            raise ValidationError({"owner": "Devices can only be registered to the current user."})
        super().perform_create(serializer)


class OfflineAuthorizationViewSet(TenantReadOnlyViewSet):
    model = models.OfflineAuthorization
    permission_domain = "devices"
    http_method_names = ["get", "post", "head", "options"]

    @action(detail=True, methods=["post"])
    @transaction.atomic
    def revoke(self, request, pk=None):
        authorization = self.get_object()
        if authorization.revoked_at is None:
            authorization.revoked_at = timezone.now()
            authorization.save(update_fields=["revoked_at", "updated_at"])
            record_audit(
                school_id=request.user.school_id,
                actor=request.user,
                event_type="devices.offline_authorization_revoked",
                object_type=authorization._meta.label_lower,
                object_id=authorization.pk,
                after={"revoked_at": authorization.revoked_at.isoformat()},
            )
        return Response(status=status.HTTP_204_NO_CONTENT)


class AuditRecordViewSet(TenantReadOnlyViewSet):
    model = models.AuditRecord
    permission_domain = "audit"


class BackupRecordViewSet(TenantReadOnlyViewSet):
    model = models.BackupRecord
    permission_domain = "backups"


class StudentStatementView(TenantAPIView):
    permission_classes = [IsAuthenticated, HasDomainPermission]
    permission_domain = "finance"

    def get(self, request):
        raw_student_id = request.query_params.get("student_id", "")
        try:
            student_id = UUID(raw_student_id)
        except (ValueError, TypeError, AttributeError) as exc:
            raise ValidationError({"student_id": "Provide a valid student UUID."}) from exc
        try:
            statement = student_statement(
                school_id=request.user.school_id,
                student_id=student_id,
            )
        except models.Student.DoesNotExist as exc:
            raise NotFound("Student not found.") from exc
        return Response(statement)


class OfflineAuthorizationIssueView(TenantAPIView):
    permission_classes = [IsAuthenticated, HasDomainPermission]
    permission_domain = "devices"

    def post(self, request):
        device_id = request.data.get("device_id")
        try:
            expires_at = datetime.fromisoformat(
                str(request.data.get("expires_at", "")).replace("Z", "+00:00")
            )
            device_uuid = UUID(str(device_id))
        except (ValueError, TypeError, AttributeError) as exc:
            raise ValidationError(
                {"detail": "Provide a device UUID and ISO-8601 expiry timestamp."}
            ) from exc
        if timezone.is_naive(expires_at):
            raise ValidationError({"expires_at": "Expiry must include a timezone."})
        scopes = request.data.get("scopes")
        if not isinstance(scopes, list) or not all(isinstance(item, str) for item in scopes):
            raise ValidationError({"scopes": "Provide a list of supported scopes."})
        try:
            authorization, token = issue_offline_authorization(
                school_id=request.user.school_id,
                actor=request.user,
                device_id=device_uuid,
                expires_at=expires_at,
                scopes=scopes,
            )
        except DjangoValidationError as exc:
            raise ValidationError(getattr(exc, "message_dict", exc.messages)) from exc
        return Response(
            {
                "id": str(authorization.pk),
                "token": token,
                "expires_at": authorization.expires_at,
                "scopes": authorization.scopes,
            },
            status=status.HTTP_201_CREATED,
        )
