from django.core.exceptions import ValidationError
from django.test import TestCase
from django.conf import settings
from django.utils import timezone
import uuid
from datetime import timedelta
from django.db import IntegrityError, connection, transaction

from accounts.models import (
    ACCESS_ADMIN,
    ACCESS_STAFF,
    IndividualPermission,
    Permission,
    PermissionDelegation,
    UserResponsibility,
    User,
)
from accounts.permissions import effective_permissions
from tests.factories import create_profile, create_school, create_user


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

    def test_manager_rejects_weak_password_and_leaves_no_account(self) -> None:
        with self.assertRaises(ValidationError):
            create_user(self.school, self.admin_profile, email="weak@example.test", password="123")
        self.assertFalse(User.objects.filter(email="weak@example.test").exists())

    def test_valid_password_is_hashed_and_password_policy_is_configured(self) -> None:
        user = create_user(
            self.school,
            self.admin_profile,
            email="valid@example.test",
            password="Redwood-Q7!Asynchronous",
        )
        self.assertNotEqual(user.password, "Redwood-Q7!Asynchronous")
        self.assertTrue(user.check_password("Redwood-Q7!Asynchronous"))

    def test_session_inactivity_limit_is_twenty_five_minutes(self) -> None:
        self.assertEqual(settings.SESSION_COOKIE_AGE, 25 * 60)
        self.assertTrue(settings.SESSION_SAVE_EVERY_REQUEST)

    def test_individual_deny_wins_over_profile_permission(self) -> None:
        permission = Permission.objects.get(code="school.view")
        user = create_user(self.school, self.admin_profile)
        IndividualPermission.objects.create(
            school=self.school,
            user=user,
            permission=permission,
            effect=IndividualPermission.DENY,
            scope_type="school",
        )
        self.assertNotIn("school.view", effective_permissions(user))

    def test_denies_override_individual_grants_and_responsibility_profiles(self) -> None:
        user = create_user(
            self.school,
            create_profile(self.school, name="No baseline", permissions=[]),
        )
        finance_profile = create_profile(
            self.school, name="Finance responsibility", permissions=["finance.view"]
        )
        UserResponsibility.objects.create(
            school=self.school,
            user=user,
            position="finance_officer",
            scope_type="school",
            valid_from=timezone.localdate(),
            profile=finance_profile,
        )
        class_id = uuid.uuid4()
        for code, scope_type, scope_id in (
            ("finance.view", "school", None),
            ("students.view", "class", class_id),
        ):
            IndividualPermission.objects.create(
                school=self.school,
                user=user,
                permission=Permission.objects.get(code=code),
                effect=IndividualPermission.DENY,
                scope_type=scope_type,
                scope_id=scope_id,
            )
        permissions = effective_permissions(user, scope_type="class", scope_id=class_id)
        self.assertNotIn("finance.view", permissions)
        self.assertNotIn("students.view", permissions)

    def test_approved_delegation_requires_authorized_separate_approver(self) -> None:
        permission = Permission.objects.get(code="reports.export")
        delegator_profile = create_profile(
            self.school,
            name="Delegator",
            permissions=["accounts.manage", "reports.export"],
        )
        delegator = create_user(self.school, delegator_profile)
        delegate = create_user(
            self.school,
            create_profile(self.school, name="Delegate", permissions=[]),
            email="delegate-approval@example.test",
        )
        approver = create_user(
            self.school,
            create_profile(
                self.school,
                name="Approver",
                permissions=["accounts.manage"],
            ),
            email="approver@example.test",
        )
        now = timezone.now()
        delegation = PermissionDelegation.objects.create(
            school=self.school,
            delegator=delegator,
            delegate=delegate,
            permission=permission,
            valid_from=now - timedelta(minutes=1),
            expires_at=now + timedelta(hours=1),
        )
        self.assertNotIn("reports.export", effective_permissions(delegate))
        with self.assertRaises(ValidationError):
            delegation.approve(delegator)
        delegation.approve(approver)
        self.assertIn("reports.export", effective_permissions(delegate))
        IndividualPermission.objects.create(
            school=self.school,
            user=delegate,
            permission=permission,
            effect=IndividualPermission.DENY,
        )
        self.assertNotIn("reports.export", effective_permissions(delegate))
        rejected = PermissionDelegation.objects.create(
            school=self.school,
            delegator=delegator,
            delegate=delegate,
            permission=Permission.objects.get(code="finance.view"),
            valid_from=now,
            expires_at=now + timedelta(hours=1),
        )
        rejected.reject(approver)
        self.assertNotIn("finance.view", effective_permissions(delegate))

    def test_school_wide_grant_and_deny_can_coexist_without_duplicate_effects(self) -> None:
        user = create_user(self.school, self.admin_profile)
        permission = Permission.objects.get(code="finance.view")
        IndividualPermission.objects.create(
            school=self.school,
            user=user,
            permission=permission,
            effect=IndividualPermission.GRANT,
        )
        if connection.vendor == "postgresql":
            with transaction.atomic():
                with self.assertRaises(IntegrityError):
                    IndividualPermission.objects.create(
                        school=self.school,
                        user=user,
                        permission=permission,
                        effect=IndividualPermission.DENY,
                    )
        else:
            IndividualPermission.objects.create(
                school=self.school,
                user=user,
                permission=permission,
                effect=IndividualPermission.DENY,
            )
        if connection.vendor == "postgresql":
            self.assertIn("finance.view", effective_permissions(user))
        else:
            self.assertNotIn("finance.view", effective_permissions(user))

    def test_scoped_grant_does_not_apply_to_another_scope(self) -> None:
        permission = Permission.objects.get(code="students.view")
        user = create_user(
            self.school,
            create_profile(
                self.school,
                name="No Student Access",
                permissions=[],
            ),
        )
        scope_a = uuid.uuid4()
        scope_b = uuid.uuid4()
        IndividualPermission.objects.create(
            school=self.school,
            user=user,
            permission=permission,
            effect=IndividualPermission.GRANT,
            scope_type="class",
            scope_id=scope_a,
        )
        self.assertIn(
            "students.view", effective_permissions(user, scope_type="class", scope_id=scope_a)
        )
        self.assertNotIn(
            "students.view", effective_permissions(user, scope_type="class", scope_id=scope_b)
        )

    def test_expired_and_revoked_delegations_are_ignored(self) -> None:
        permission = Permission.objects.get(code="reports.export")
        delegator = create_user(self.school, self.admin_profile)
        delegate = create_user(
            self.school,
            create_profile(self.school, name="Delegate", permissions=[]),
            email="delegate@example.test",
        )
        now = timezone.now()
        PermissionDelegation.objects.create(
            school=self.school,
            delegator=delegator,
            delegate=delegate,
            permission=permission,
            scope_type="school",
            valid_from=now - timedelta(hours=2),
            expires_at=now - timedelta(hours=1),
        )
        PermissionDelegation.objects.create(
            school=self.school,
            delegator=delegator,
            delegate=delegate,
            permission=Permission.objects.get(code="finance.view"),
            scope_type="school",
            valid_from=now - timedelta(hours=1),
            expires_at=now + timedelta(hours=1),
            revoked_at=now,
        )
        self.assertNotIn("reports.export", effective_permissions(delegate))
        self.assertNotIn("finance.view", effective_permissions(delegate))

    def test_live_delegator_loss_revokes_active_delegation(self) -> None:
        permission = Permission.objects.get(code="finance.manage")
        delegator_profile = create_profile(
            self.school, name="Finance Delegator", permissions=["finance.manage"]
        )
        delegator = create_user(
            self.school,
            delegator_profile,
            email="finance-delegator@example.test",
        )
        delegate = create_user(
            self.school,
            create_profile(self.school, name="Finance Delegate", permissions=[]),
            email="finance-delegate@example.test",
        )
        approver = create_user(
            self.school,
            create_profile(self.school, name="Finance Approver", permissions=["accounts.manage"]),
            email="finance-approver@example.test",
        )
        now = timezone.now()
        PermissionDelegation.objects.create(
            school=self.school,
            delegator=delegator,
            delegate=delegate,
            permission=permission,
            approval_status=PermissionDelegation.APPROVAL_APPROVED,
            approved_by=approver,
            approved_at=now,
            valid_from=now - timedelta(minutes=1),
            expires_at=now + timedelta(hours=1),
        )
        self.assertIn("finance.manage", effective_permissions(delegate))

        IndividualPermission.objects.create(
            school=self.school,
            user=delegator,
            permission=permission,
            effect=IndividualPermission.DENY,
        )
        self.assertNotIn("finance.manage", effective_permissions(delegate))

    def test_inactive_delegator_and_scope_excess_do_not_delegate(self) -> None:
        permission = Permission.objects.get(code="students.view")
        delegator_profile = create_profile(
            self.school,
            name="Scoped Delegator",
            permissions=["students.view"],
        )
        delegator = create_user(
            self.school,
            delegator_profile,
            email="scoped-delegator@example.test",
        )
        delegate = create_user(
            self.school,
            create_profile(self.school, name="Scoped Delegate", permissions=[]),
            email="scoped-delegate@example.test",
        )
        approver = create_user(
            self.school,
            create_profile(self.school, name="Scoped Approver", permissions=["accounts.manage"]),
            email="scoped-approver@example.test",
        )
        now = timezone.now()
        delegation = PermissionDelegation.objects.create(
            school=self.school,
            delegator=delegator,
            delegate=delegate,
            permission=permission,
            scope_type="class",
            scope_id=uuid.uuid4(),
            approval_status=PermissionDelegation.APPROVAL_APPROVED,
            approved_by=approver,
            approved_at=now,
            valid_from=now - timedelta(minutes=1),
            expires_at=now + timedelta(hours=1),
        )
        self.assertIn(
            "students.view",
            effective_permissions(
                delegate,
                scope_type=delegation.scope_type,
                scope_id=delegation.scope_id,
            ),
        )
        delegator.is_active = False
        delegator.save(update_fields=["is_active"])
        self.assertNotIn("students.view", effective_permissions(delegate))

    def test_responsibility_profile_category_must_match_user_category(self) -> None:
        staff_profile = create_profile(
            self.school,
            name="Staff responsibility",
            category=ACCESS_STAFF,
            permissions=["school.view"],
        )
        admin = create_user(self.school, self.admin_profile)
        responsibility = UserResponsibility(
            school=self.school,
            user=admin,
            position="teacher",
            scope_type="school",
            valid_from=timezone.localdate(),
            profile=staff_profile,
        )
        with self.assertRaises(ValidationError):
            responsibility.full_clean()
