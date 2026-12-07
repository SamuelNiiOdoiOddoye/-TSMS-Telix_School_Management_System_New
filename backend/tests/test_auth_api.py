from django.test import TestCase, override_settings
from django.core.cache import cache
from rest_framework.test import APIClient
import uuid

from accounts.models import ACCESS_STAFF, PermissionDelegation
from records.models import AuditEvent
from tests.factories import create_profile, create_school, create_user


@override_settings(
    REST_FRAMEWORK={
        "DEFAULT_AUTHENTICATION_CLASSES": [
            "rest_framework.authentication.SessionAuthentication",
        ],
        "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
        "DEFAULT_THROTTLE_RATES": {"login": "1000/minute"},
    }
)
class AuthApiTests(TestCase):
    def setUp(self) -> None:
        self.school = create_school()
        self.admin_profile = create_profile(self.school)
        self.admin = create_user(self.school, self.admin_profile)
        self.staff_profile = create_profile(
            self.school,
            name="Staff",
            category=ACCESS_STAFF,
            permissions=["school.view"],
        )
        self.staff = create_user(
            self.school,
            self.staff_profile,
            email="staff@example.test",
            category=ACCESS_STAFF,
            official_position="teacher",
        )
        self.other_school = create_school(name="South School")
        self.other_profile = create_profile(self.other_school)
        self.other_admin = create_user(
            self.other_school,
            self.other_profile,
            email="admin@example.test",
        )
        self.client = APIClient(enforce_csrf_checks=True)

    def csrf_token(self) -> str:
        response = self.client.get("/api/v1/auth/csrf/")
        self.assertEqual(response.status_code, 200)
        return response.json()["csrfToken"]

    def login(
        self, *, school_id=None, email="admin@example.test", password="School-safe-Password-908!"
    ):
        token = self.csrf_token()
        return self.client.post(
            "/api/v1/auth/login/",
            {
                "school_id": str(school_id or self.school.pk),
                "email": email,
                "password": password,
            },
            format="json",
            HTTP_X_CSRFTOKEN=token,
        )

    def test_health_is_public_and_checks_the_database(self) -> None:
        response = self.client.get("/api/v1/health/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    def test_login_me_and_logout_use_a_school_bound_session(self) -> None:
        response = self.login()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["user"]["email"], self.admin.email)
        self.assertEqual(response.json()["user"]["school"], str(self.school.pk))
        self.assertIn("accounts.manage", response.json()["user"]["permissions"])
        self.assertNotIn("password", response.json()["user"])
        self.assertNotIn("last_login", response.json()["user"])

        me = self.client.get("/api/v1/auth/me/")
        self.assertEqual(me.status_code, 200)
        self.assertEqual(me.json()["user"]["permission_profile"], str(self.admin_profile.pk))

        logout = self.client.post(
            "/api/v1/auth/logout/",
            {},
            format="json",
            HTTP_X_CSRFTOKEN=self.csrf_token(),
        )
        self.assertEqual(logout.status_code, 204)
        self.assertEqual(self.client.get("/api/v1/auth/me/").status_code, 403)

    def test_authenticated_user_permissions_include_current_assignments(self) -> None:
        self.assertEqual(self.login(email=self.staff.email).status_code, 200)
        user = self.client.get("/api/v1/auth/me/").json()["user"]
        self.assertEqual(user["permissions"], ["school.view"])

    def test_password_change_rotates_current_session_and_invalidates_other_sessions(self) -> None:
        self.assertEqual(self.login().status_code, 200)
        other_client = APIClient(enforce_csrf_checks=True)
        other_csrf = other_client.get("/api/v1/auth/csrf/").json()["csrfToken"]
        other_login = other_client.post(
            "/api/v1/auth/login/",
            {
                "school_id": str(self.school.pk),
                "email": self.admin.email,
                "password": "School-safe-Password-908!",
            },
            format="json",
            HTTP_X_CSRFTOKEN=other_csrf,
        )
        self.assertEqual(other_login.status_code, 200)

        response = self.client.post(
            "/api/v1/auth/password/",
            {
                "current_password": "School-safe-Password-908!",
                "new_password": "Changed-Q7!Asynchronous-Password",
                "confirm_new_password": "Changed-Q7!Asynchronous-Password",
            },
            format="json",
            HTTP_X_CSRFTOKEN=self.csrf_token(),
        )
        self.assertEqual(response.status_code, 204)
        self.assertEqual(self.client.get("/api/v1/auth/me/").status_code, 200)
        self.assertEqual(other_client.get("/api/v1/auth/me/").status_code, 403)
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.check_password("Changed-Q7!Asynchronous-Password"))

    def test_deactivated_user_session_is_invalidated(self) -> None:
        self.assertEqual(self.login().status_code, 200)
        self.admin.is_active = False
        self.admin.save(update_fields=["is_active"])
        self.assertEqual(self.client.get("/api/v1/auth/me/").status_code, 403)

    def test_session_expiry_is_configured_for_inactivity_and_logout_clears_it(self) -> None:
        self.assertEqual(self.login().status_code, 200)
        session = self.client.session
        self.assertEqual(session.get_expiry_age(), 25 * 60)
        token = self.csrf_token()
        self.assertEqual(
            self.client.post(
                "/api/v1/auth/logout/",
                {},
                format="json",
                HTTP_X_CSRFTOKEN=token,
            ).status_code,
            204,
        )
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_wrong_password_and_wrong_school_have_the_same_response(self) -> None:
        bad_password = self.login(password="incorrect")
        cache.clear()
        wrong_school = self.login(school_id=uuid.uuid4())
        self.assertEqual(bad_password.status_code, 401)
        self.assertEqual(wrong_school.status_code, 401)
        self.assertEqual(bad_password.json(), wrong_school.json())

    def test_login_requires_csrf_token(self) -> None:
        response = self.client.post(
            "/api/v1/auth/login/",
            {
                "school_id": str(self.school.pk),
                "email": self.admin.email,
                "password": "School-safe-Password-908!",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 403)

    def test_account_permission_is_required_at_the_api_boundary(self) -> None:
        self.assertEqual(self.login().status_code, 200)
        self.assertEqual(
            self.client.get("/api/v1/permission-profiles/").status_code,
            200,
        )

        self.client = APIClient(enforce_csrf_checks=True)
        self.assertEqual(self.login(email=self.staff.email).status_code, 200)
        denied = self.client.get("/api/v1/permission-profiles/")
        self.assertEqual(denied.status_code, 403)

    def test_account_manager_can_create_school_staff_with_profile(self) -> None:
        self.assertEqual(self.login().status_code, 200)
        response = self.client.post(
            "/api/v1/users/",
            {
                "email": "new.teacher@example.test",
                "first_name": "New",
                "last_name": "Teacher",
                "access_category": ACCESS_STAFF,
                "official_position": "teacher",
                "permission_profile": str(self.staff_profile.pk),
                "password": "New-Teacher-Password-908!",
            },
            format="json",
            HTTP_X_CSRFTOKEN=self.csrf_token(),
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["official_position"], "teacher")

    def test_delegation_endpoint_creates_tenant_scoped_pending_request(self) -> None:
        self.assertEqual(self.login().status_code, 200)
        response = self.client.post(
            "/api/v1/delegations/",
            {
                "delegate": str(self.staff.pk),
                "permission": "school.view",
                "scope_type": "school",
                "valid_from": "2026-12-07T00:00:00Z",
                "expires_at": "2026-12-08T00:00:00Z",
            },
            format="json",
            HTTP_X_CSRFTOKEN=self.csrf_token(),
        )
        self.assertEqual(response.status_code, 201)
        delegation = PermissionDelegation.objects.get(pk=response.json()["id"])
        self.assertEqual(delegation.approval_status, PermissionDelegation.APPROVAL_PENDING)
        self.assertEqual(self.client.get("/api/v1/delegations/").status_code, 200)
        self.assertTrue(
            AuditEvent.objects.filter(action="delegation.created", school=self.school).exists()
        )

    def test_same_email_in_two_schools_does_not_cross_authenticate(self) -> None:
        response = self.login(school_id=self.other_school.pk)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["user"]["school"], str(self.other_school.pk))
        self.assertEqual(response.json()["user"]["id"], str(self.other_admin.pk))
