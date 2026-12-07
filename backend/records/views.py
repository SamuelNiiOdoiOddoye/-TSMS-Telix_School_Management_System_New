from rest_framework import generics
from rest_framework.permissions import BasePermission, IsAuthenticated

from accounts.permissions import RECORDS_MANAGE, SCHOOL_VIEW, effective_permissions
from accounts.views import TenantAPIView
from records.models import AcademicYear, Assessment, Attendance, Enrollment, Expense, Payment, PaymentCandidate, SchoolClass, Student, Subject, Teacher, Term
from records.serializers import (
    AttendanceSerializer,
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
