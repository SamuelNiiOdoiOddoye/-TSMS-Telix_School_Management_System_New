from django.urls import path

from records.views import (
    AttendanceListCreateView,
    EnrollmentListCreateView,
    PaymentListCreateView,
    StudentListCreateView,
    SubjectListCreateView,
    TeacherListCreateView,
)

urlpatterns = [
    path("students/", StudentListCreateView.as_view()),
    path("teachers/", TeacherListCreateView.as_view()),
    path("subjects/", SubjectListCreateView.as_view()),
    path("enrollments/", EnrollmentListCreateView.as_view()),
    path("payments/", PaymentListCreateView.as_view()),
    path("attendance/", AttendanceListCreateView.as_view()),
]
