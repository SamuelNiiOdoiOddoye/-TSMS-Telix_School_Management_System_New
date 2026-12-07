from django.urls import path

from records.views import (
    AttendanceListCreateView,
    AttendanceDetailView,
    EnrollmentDetailView,
    EnrollmentListCreateView,
    PaymentDetailView,
    PaymentListCreateView,
    StudentDetailView,
    StudentListCreateView,
    SubjectDetailView,
    SubjectListCreateView,
    TeacherDetailView,
    TeacherListCreateView,
)

urlpatterns = [
    path("students/", StudentListCreateView.as_view()),
    path("teachers/", TeacherListCreateView.as_view()),
    path("subjects/", SubjectListCreateView.as_view()),
    path("enrollments/", EnrollmentListCreateView.as_view()),
    path("payments/", PaymentListCreateView.as_view()),
    path("attendance/", AttendanceListCreateView.as_view()),
    path("students/<uuid:pk>/", StudentDetailView.as_view()),
    path("teachers/<uuid:pk>/", TeacherDetailView.as_view()),
    path("subjects/<uuid:pk>/", SubjectDetailView.as_view()),
    path("enrollments/<uuid:pk>/", EnrollmentDetailView.as_view()),
    path("payments/<uuid:pk>/", PaymentDetailView.as_view()),
    path("attendance/<uuid:pk>/", AttendanceDetailView.as_view()),
]
