from django.urls import path

from accounts.views import (
    CsrfTokenView,
    CurrentSchoolView,
    HealthView,
    LoginView,
    LogoutView,
    MeView,
    PermissionProfileListView,
)

urlpatterns = [
    path("health/", HealthView.as_view(), name="health"),
    path("auth/csrf/", CsrfTokenView.as_view(), name="csrf-token"),
    path("auth/login/", LoginView.as_view(), name="login"),
    path("auth/logout/", LogoutView.as_view(), name="logout"),
    path("auth/me/", MeView.as_view(), name="current-user"),
    path("school/current/", CurrentSchoolView.as_view(), name="current-school"),
    path(
        "permission-profiles/",
        PermissionProfileListView.as_view(),
        name="permission-profiles",
    ),
]
