from django.db import IntegrityError, transaction
from rest_framework import generics, status
from rest_framework.permissions import BasePermission, IsAuthenticated
from rest_framework.response import Response

from accounts.permissions import RECORDS_MANAGE, SCHOOL_VIEW, effective_permissions
from accounts.views import TenantAPIView
from records.models import (
    AcademicYear,
    Assessment,
    Attendance,
    AuditEvent,
    Enrollment,
    Expense,
    Payment,
    PaymentCandidate,
    SchoolClass,
    Student,
    Subject,
    Teacher,
    Term,
)
from records.audit import AuditEventService
from records.serializers import (
    AttendanceSerializer,
    AuditEventSerializer,
    AcademicYearSerializer,
    AssessmentSerializer,
    EnrollmentSerializer,
    PaymentSerializer,
    PaymentCandidateSerializer,
    ExpenseSerializer,
    SchoolClassSerializer,
    StudentSerializer,
    SubjectSerializer,
    TeacherSerializer,
    TermSerializer,
)


class HasRecordPermission(BasePermission):
    def has_permission(self, request, view) -> bool:
        required = SCHOOL_VIEW if request.method in {"GET", "HEAD", "OPTIONS"} else RECORDS_MANAGE
        return required in effective_permissions(request.user)


class SchoolRecordListCreateView(TenantAPIView, generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated, HasRecordPermission]

    def get_queryset(self):
        return self.model.objects.filter(school_id=self.request.user.school_id)


class SchoolRecordDetailView(TenantAPIView, generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated, HasRecordPermission]

    def get_queryset(self):
        return self.model.objects.filter(school_id=self.request.user.school_id)


class StudentListCreateView(SchoolRecordListCreateView):
    model = Student
    serializer_class = StudentSerializer


class TeacherListCreateView(SchoolRecordListCreateView):
    model = Teacher
    serializer_class = TeacherSerializer


class SubjectListCreateView(SchoolRecordListCreateView):
    model = Subject
    serializer_class = SubjectSerializer


class EnrollmentListCreateView(SchoolRecordListCreateView):
    model = Enrollment
    serializer_class = EnrollmentSerializer


class PaymentListCreateView(SchoolRecordListCreateView):
    model = Payment
    serializer_class = PaymentSerializer


class AttendanceListCreateView(SchoolRecordListCreateView):
    model = Attendance
    serializer_class = AttendanceSerializer


class StudentDetailView(SchoolRecordDetailView):
    model = Student
    serializer_class = StudentSerializer


class TeacherDetailView(SchoolRecordDetailView):
    model = Teacher
    serializer_class = TeacherSerializer


class SubjectDetailView(SchoolRecordDetailView):
    model = Subject
    serializer_class = SubjectSerializer


class EnrollmentDetailView(SchoolRecordDetailView):
    model = Enrollment
    serializer_class = EnrollmentSerializer


class PaymentDetailView(SchoolRecordDetailView):
    model = Payment
    serializer_class = PaymentSerializer


class AttendanceDetailView(SchoolRecordDetailView):
    model = Attendance
    serializer_class = AttendanceSerializer


class AcademicYearListCreateView(SchoolRecordListCreateView):
    model = AcademicYear
    serializer_class = AcademicYearSerializer


class TermListCreateView(SchoolRecordListCreateView):
    model = Term
    serializer_class = TermSerializer


class SchoolClassListCreateView(SchoolRecordListCreateView):
    model = SchoolClass
    serializer_class = SchoolClassSerializer


class AssessmentListCreateView(SchoolRecordListCreateView):
    model = Assessment
    serializer_class = AssessmentSerializer


class ExpenseListCreateView(SchoolRecordListCreateView):
    model = Expense
    serializer_class = ExpenseSerializer


class AcademicYearDetailView(SchoolRecordDetailView):
    model = AcademicYear
    serializer_class = AcademicYearSerializer


class TermDetailView(SchoolRecordDetailView):
    model = Term
    serializer_class = TermSerializer


class SchoolClassDetailView(SchoolRecordDetailView):
    model = SchoolClass
    serializer_class = SchoolClassSerializer


class AssessmentDetailView(SchoolRecordDetailView):
    model = Assessment
    serializer_class = AssessmentSerializer


class ExpenseDetailView(SchoolRecordDetailView):
    model = Expense
    serializer_class = ExpenseSerializer


class PaymentCandidateListCreateView(SchoolRecordListCreateView):
    model = PaymentCandidate
    serializer_class = PaymentCandidateSerializer


class PaymentCandidateDetailView(SchoolRecordDetailView):
    model = PaymentCandidate
    serializer_class = PaymentCandidateSerializer


class PaymentCandidateApproveView(TenantAPIView, generics.GenericAPIView):
    permission_classes = [IsAuthenticated, HasRecordPermission]
    serializer_class = PaymentCandidateSerializer

    def post(self, request, pk):
        try:
            with transaction.atomic():
                candidate = PaymentCandidate.objects.select_for_update().get(
                    pk=pk, school_id=request.user.school_id
                )
                if candidate.status != PaymentCandidate.PENDING:
                    return Response(
                        {"detail": "Only pending candidates can be approved."},
                        status=status.HTTP_409_CONFLICT,
                    )
                student_id = request.data.get("student_id") or candidate.matched_student_id
                student = Student.objects.filter(
                    pk=student_id, school_id=request.user.school_id
                ).first()
                if student is None:
                    return Response(
                        {"detail": "A student match is required before approval."},
                        status=status.HTTP_400_BAD_REQUEST,
                    )
                payment = Payment.objects.create(
                    school_id=request.user.school_id,
                    external_id=candidate.external_id,
                    student=student,
                    payment_date=candidate.transaction_date,
                    amount=candidate.amount,
                    reference=candidate.reference,
                )
                candidate.matched_student = student
                candidate.status = PaymentCandidate.APPROVED
                candidate.save(update_fields=["matched_student", "status", "updated_at"])
                AuditEventService().append(
                    request.user.school_id,
                    str(request.user.id),
                    "payment.candidate.approved",
                    {
                        "candidate_id": str(candidate.id),
                        "payment_id": str(payment.id),
                        "student_id": str(student.id),
                    },
                )
        except PaymentCandidate.DoesNotExist:
            return Response(status=status.HTTP_404_NOT_FOUND)
        except IntegrityError:
            return Response(
                {"detail": "This candidate has already been posted."},
                status=status.HTTP_409_CONFLICT,
            )
        return Response(
            {
                "candidate": PaymentCandidateSerializer(candidate).data,
                "payment_id": str(payment.id),
            },
            status=status.HTTP_201_CREATED,
        )


class AuditEventListView(TenantAPIView, generics.ListAPIView):
    permission_classes = [IsAuthenticated, HasRecordPermission]
    serializer_class = AuditEventSerializer

    def get_queryset(self):
        return AuditEvent.objects.filter(school_id=self.request.user.school_id).order_by(
            "-occurred_at", "-id"
        )
