from django.urls import include, path
from rest_framework.routers import DefaultRouter

from schoolops import views


router = DefaultRouter()
for prefix, viewset, basename in (
    ("school-configurations", views.SchoolConfigurationViewSet, "school-configuration"),
    ("branches", views.BranchViewSet, "branch"),
    ("departments", views.DepartmentViewSet, "department"),
    ("staff", views.StaffMemberViewSet, "staff"),
    ("employment-history", views.EmploymentHistoryViewSet, "employment-history"),
    ("students", views.StudentViewSet, "student"),
    ("admissions", views.AdmissionViewSet, "admission"),
    ("student-status-history", views.StudentStatusHistoryViewSet, "student-status-history"),
    ("academic-years", views.AcademicYearViewSet, "academic-year"),
    ("terms", views.TermViewSet, "term"),
    ("classes", views.ClassGroupViewSet, "class-group"),
    ("subjects", views.SubjectViewSet, "subject"),
    ("teaching-assignments", views.TeachingAssignmentViewSet, "teaching-assignment"),
    ("enrollments", views.EnrollmentViewSet, "enrollment"),
    ("attendance", views.AttendanceRecordViewSet, "attendance"),
    ("subject-attendance", views.SubjectAttendanceViewSet, "subject-attendance"),
    ("assessments", views.AssessmentViewSet, "assessment"),
    ("assessment-results", views.AssessmentResultViewSet, "assessment-result"),
    ("fee-structures", views.FeeStructureViewSet, "fee-structure"),
    ("student-charges", views.StudentChargeViewSet, "student-charge"),
    ("payments", views.FeePaymentViewSet, "payment"),
    ("finance/statement-uploads", views.StatementUploadViewSet, "statement-upload"),
    (
        "finance/statement-transactions",
        views.StatementTransactionViewSet,
        "statement-transaction",
    ),
    ("payment-allocations", views.PaymentAllocationViewSet, "payment-allocation"),
    ("refunds", views.FeeRefundViewSet, "refund"),
    ("refund-allocations", views.RefundAllocationViewSet, "refund-allocation"),
    ("documents", views.SecureDocumentViewSet, "document"),
    ("devices", views.RegisteredDeviceViewSet, "device"),
    ("offline-authorizations", views.OfflineAuthorizationViewSet, "offline-authorization"),
    ("audit-records", views.AuditRecordViewSet, "audit-record"),
    ("backups", views.BackupRecordViewSet, "backup"),
):
    router.register(prefix, viewset, basename=basename)

urlpatterns = [
    path(
        "offline-authorizations/issue/",
        views.OfflineAuthorizationIssueView.as_view(),
        name="offline-authorization-issue",
    ),
    path("finance/statements/", views.StudentStatementView.as_view(), name="student-statement"),
    path("", include(router.urls)),
]
