from rest_framework import generics
from rest_framework.permissions import IsAuthenticated

from accounts.permissions import HasSchoolPermission, SCHOOL_VIEW
from accounts.views import TenantAPIView
from records.models import Attendance, Enrollment, Payment, Student, Subject, Teacher
from records.serializers import (
    AttendanceSerializer,
    EnrollmentSerializer,
    PaymentSerializer,
    StudentSerializer,
    SubjectSerializer,
    TeacherSerializer,
)


class SchoolRecordListCreateView(TenantAPIView, generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated, HasSchoolPermission]
    required_permission = SCHOOL_VIEW

    def get_queryset(self):
        return self.model.objects.filter(school_id=self.request.user.school_id)


class SchoolRecordDetailView(TenantAPIView, generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated, HasSchoolPermission]
    required_permission = SCHOOL_VIEW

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
