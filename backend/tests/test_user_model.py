from django.core.exceptions import ValidationError
from django.test import TestCase

from accounts.models import ACCESS_ADMIN, ACCESS_STAFF, User
from backend.tests.factories import create_profile, create_school, create_user


class UserModelTests(TestCase):
    def setUp(self) -> None:
        self.school = create_school()
        self.admin_profile = create_profile(self.school)

    def test_user_emails_are_casefolded_and_password_is_hashed(self) -> None:
        user = create_user(self.school, self.admin_profile, email="  Admin@Example.Test ")
        self.assertEqual(user.email, "admin@example.test")
        self.assertNotEqual(user.password, "School-safe-Password-908!")
        self.assertTrue(user.check_password("School-safe-Password-908!"))

    def test_user_must_not_reference_another_schools_profile(self) -> None:
        other_school = create_school(name="Other School")
        other_profile = create_profile(other_school)
        user = User(
            email="person@example.test",
            school=self.school,
            access_category=ACCESS_ADMIN,
            official_position="headteacher_principal",
            permission_profile=other_profile,
        )
        with self.assertRaises(ValidationError):
            user.full_clean()

    def test_official_position_other_requires_custom_text(self) -> None:
        user = User(
            email="person@example.test",
            school=self.school,
            access_category=ACCESS_STAFF,
            official_position="other",
        )
        with self.assertRaises(ValidationError):
            user.full_clean()
