"""Live PostgreSQL RLS assertions; never interpret SQLite success as RLS proof."""

import uuid
from unittest import skipIf

from django.apps import apps
from django.db import DatabaseError, connection, transaction
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TransactionTestCase

from accounts.models import ACCESS_ADMIN, Permission, PermissionProfile, User
from tenancy.context import set_current_tenant
from tenancy.models import School
from tests.factories import create_profile


class VerifyRLSCommandTests(TransactionTestCase):
    def test_verify_rls_rejects_sqlite_as_a_security_fallback(self) -> None:
        if connection.vendor == "postgresql":
            self.skipTest("This negative test targets the SQLite environment.")
        with self.assertRaisesRegex(CommandError, "requires PostgreSQL"):
            call_command("verify_rls")


@skipIf(
    connection.vendor != "postgresql", "PostgreSQL RLS assertions require a live PostgreSQL server."
)
class PostgresTenantRLSTests(TransactionTestCase):
    reset_sequences = True

    def setUp(self) -> None:
        self.school_a_id = uuid.uuid4()
        self.school_b_id = uuid.uuid4()
        with transaction.atomic():
            set_current_tenant(self.school_a_id)
            self.school_a = School.objects.create(
                id=self.school_a_id,
                name="Tenant A",
                slug=f"tenant-a-{self.school_a_id.hex[:8]}",
            )
            self.profile_a = create_profile(
                self.school_a,
                name="A profile",
                permissions=["accounts.manage"],
            )
            self.user_a = User.objects.create_user(
                "admin@tenant-a.test",
                "Postgres-only-Password-908!",
                school=self.school_a,
                access_category=ACCESS_ADMIN,
                official_position="headteacher_principal",
                permission_profile=self.profile_a,
            )
            set_current_tenant(self.school_b_id)
            self.school_b = School.objects.create(
                id=self.school_b_id,
                name="Tenant B",
                slug=f"tenant-b-{self.school_b_id.hex[:8]}",
            )
            self.profile_b = create_profile(
                self.school_b,
                name="B profile",
                permissions=["accounts.manage"],
            )
            self.user_b = User.objects.create_user(
                "admin@tenant-b.test",
                "Postgres-only-Password-908!",
                school=self.school_b,
                access_category=ACCESS_ADMIN,
                official_position="headteacher_principal",
                permission_profile=self.profile_b,
            )

    def test_catalog_confirms_rls_is_enabled_and_forced_for_every_tenant_table(self) -> None:
        expected = {
            "tenancy_school",
            "accounts_permissionprofile",
            "accounts_user",
            "accounts_individualpermission",
            "accounts_userresponsibility",
            "accounts_permissiondelegation",
            "accounts_permissionprofile_permission_catalog",
        }
        expected.update(
            model._meta.db_table for model in apps.get_app_config("schoolops").get_models()
        )
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT c.relname, c.relrowsecurity, c.relforcerowsecurity
                FROM pg_class c
                JOIN pg_namespace n ON n.oid = c.relnamespace
                WHERE n.nspname = current_schema() AND c.relname::text = ANY(%s)
                """,
                [list(expected)],
            )
            state = {row[0]: (row[1], row[2]) for row in cursor.fetchall()}
        self.assertEqual(set(state), expected)
        self.assertTrue(all(enabled and forced for enabled, forced in state.values()))

    def test_schoolops_policies_scope_every_table_to_the_current_tenant(self) -> None:
        expected = {model._meta.db_table for model in apps.get_app_config("schoolops").get_models()}
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT tablename, policyname, qual, with_check
                FROM pg_policies
                WHERE schemaname = current_schema()
                  AND tablename = ANY(%s)
                """,
                [list(expected)],
            )
            policies = cursor.fetchall()
        self.assertEqual({row[0] for row in policies}, expected)
        self.assertEqual(len(policies), len(expected))
        for _table, name, using, with_check in policies:
            self.assertEqual(name, "tenant_isolation")
            for expression in (using, with_check):
                compact = "".join(expression.lower().split())
                self.assertTrue("school_id::text" in compact or "(school_id)::text" in compact)
                self.assertIn("current_setting('app.tenant_id'", compact)

    def test_schoolops_rows_are_isolated_by_tenant(self) -> None:
        from schoolops.models import Branch

        with transaction.atomic():
            set_current_tenant(self.school_a_id)
            branch_a = Branch.objects.create(school=self.school_a, name="A", code="A")
            set_current_tenant(self.school_b_id)
            branch_b = Branch.objects.create(school=self.school_b, name="B", code="B")
            self.assertEqual(
                list(Branch.objects.values_list("pk", flat=True)),
                [branch_b.pk],
            )
            set_current_tenant(self.school_a_id)
            self.assertEqual(
                list(Branch.objects.values_list("pk", flat=True)),
                [branch_a.pk],
            )

    def test_schoolops_composite_foreign_key_rejects_cross_school_relations(self) -> None:
        from schoolops.models import Branch, Department

        with transaction.atomic():
            set_current_tenant(self.school_a_id)
            branch_a = Branch.objects.create(school=self.school_a, name="A", code="A")
            set_current_tenant(self.school_b_id)
            branch_b = Branch.objects.create(school=self.school_b, name="B", code="B")
            set_current_tenant(self.school_a_id)
            Department.objects.create(
                school=self.school_a,
                branch=branch_a,
                name="Valid",
                code="VALID",
            )
            with self.assertRaises(DatabaseError) as error:
                with transaction.atomic():
                    Department.objects.create(
                        school=self.school_a,
                        branch=branch_b,
                        name="Invalid",
                        code="INVALID",
                    )
            self.assertEqual(error.exception.__cause__.sqlstate, "23503")

    def test_audit_records_reject_direct_updates_and_deletes(self) -> None:
        from schoolops.models import AuditRecord

        with transaction.atomic():
            set_current_tenant(self.school_a_id)
            record = AuditRecord.objects.create(
                school=self.school_a,
                actor=self.user_a,
                event_type="test.created",
                object_type="test.record",
            )
            for operation in (
                lambda: AuditRecord.objects.filter(pk=record.pk).update(event_type="forged"),
                lambda: AuditRecord.objects.filter(pk=record.pk).delete(),
            ):
                with self.assertRaises(DatabaseError):
                    with transaction.atomic():
                        operation()

    def test_missing_context_fails_closed_and_tenant_reads_are_isolated(self) -> None:
        with transaction.atomic():
            set_current_tenant(None)
            self.assertEqual(School.objects.count(), 0)
            self.assertEqual(PermissionProfile.objects.count(), 0)
            self.assertEqual(User.objects.count(), 0)

            set_current_tenant(self.school_a_id)
            self.assertEqual(list(School.objects.values_list("pk", flat=True)), [self.school_a_id])
            self.assertEqual(
                list(PermissionProfile.objects.values_list("pk", flat=True)),
                [self.profile_a.pk],
            )
            self.assertEqual(list(User.objects.values_list("pk", flat=True)), [self.user_a.pk])

            set_current_tenant(self.school_b_id)
            self.assertEqual(list(School.objects.values_list("pk", flat=True)), [self.school_b_id])
            self.assertEqual(
                list(PermissionProfile.objects.values_list("pk", flat=True)),
                [self.profile_b.pk],
            )
            self.assertEqual(list(User.objects.values_list("pk", flat=True)), [self.user_b.pk])

    def test_cross_tenant_insert_and_tenant_move_are_rejected(self) -> None:
        with transaction.atomic():
            set_current_tenant(self.school_a_id)
            with self.assertRaises(DatabaseError) as insert_error:
                with transaction.atomic():
                    PermissionProfile.objects.create(
                        school=self.school_b,
                        name="Forged tenant profile",
                        access_category=ACCESS_ADMIN,
                    )
            self.assertEqual(insert_error.exception.__cause__.sqlstate, "42501")

            with self.assertRaises(DatabaseError) as update_error:
                with transaction.atomic():
                    PermissionProfile.objects.filter(pk=self.profile_a.pk).update(
                        school_id=self.school_b_id
                    )
            self.assertEqual(update_error.exception.__cause__.sqlstate, "42501")

    def test_database_role_cannot_bypass_rls(self) -> None:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT rolsuper, rolbypassrls FROM pg_roles WHERE rolname = current_user"
            )
            role = cursor.fetchone()
        self.assertIsNotNone(role)
        self.assertFalse(role[0])
        self.assertFalse(role[1])

    def test_database_rejects_delegation_self_approval_and_invalid_scope(self) -> None:
        with transaction.atomic():
            set_current_tenant(self.school_a_id)
            with self.assertRaises(DatabaseError) as scope_error:
                with transaction.atomic():
                    with connection.cursor() as cursor:
                        cursor.execute(
                            """
                            INSERT INTO accounts_permissiondelegation
                            (id, scope_type, scope_id, valid_from, expires_at, revoked_at,
                             approval_status, approved_at, created_at, approved_by_id,
                             delegate_id, delegator_id, permission_id, school_id)
                            VALUES
                            (%s, 'class', NULL, now(), now() + interval '1 hour', NULL,
                             'approved', now(), now(), %s, %s, %s, 'school.view', %s)
                            """,
                            [
                                uuid.uuid4(),
                                self.user_a.pk,
                                self.user_b.pk,
                                self.user_a.pk,
                                self.school_a_id,
                            ],
                        )
            self.assertEqual(scope_error.exception.__cause__.sqlstate, "23514")

        with transaction.atomic():
            set_current_tenant(self.school_a_id)
            with self.assertRaises(DatabaseError) as self_approval_error:
                with transaction.atomic():
                    with connection.cursor() as cursor:
                        cursor.execute(
                            """
                            INSERT INTO accounts_permissiondelegation
                            (id, scope_type, scope_id, valid_from, expires_at, revoked_at,
                             approval_status, approved_at, created_at, approved_by_id,
                             delegate_id, delegator_id, permission_id, school_id)
                            VALUES
                            (%s, 'school', NULL, now(), now() + interval '1 hour', NULL,
                             'approved', now(), now(), %s, %s, %s, 'school.view', %s)
                            """,
                            [
                                uuid.uuid4(),
                                self.user_a.pk,
                                self.user_b.pk,
                                self.user_a.pk,
                                self.school_a_id,
                            ],
                        )
            self.assertEqual(self_approval_error.exception.__cause__.sqlstate, "23514")

    def test_direct_sql_cannot_bypass_delegation_approval_authority(self) -> None:
        from accounts.models import ACCESS_STAFF

        with transaction.atomic():
            set_current_tenant(self.school_a_id)
            staff_profile = PermissionProfile.objects.create(
                school=self.school_a,
                name="No approval authority",
                access_category=ACCESS_STAFF,
            )
            staff_profile.permission_catalog.clear()
            Permission.objects.get_or_create(code="school.view", defaults={"label": "View school"})
            staff = User.objects.create_user(
                "staff-no-authority@tenant-a.test",
                "Postgres-only-Staff-908!",
                school=self.school_a,
                access_category=ACCESS_STAFF,
                official_position="teacher",
                permission_profile=staff_profile,
            )
            delegate = User.objects.create_user(
                "staff-delegate@tenant-a.test",
                "Postgres-only-Delegate-908!",
                school=self.school_a,
                access_category=ACCESS_STAFF,
                official_position="teacher",
                permission_profile=staff_profile,
            )
            delegation_id = uuid.uuid4()
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO accounts_permissiondelegation
                    (id, scope_type, scope_id, valid_from, expires_at, revoked_at,
                     approval_status, approved_at, created_at, approved_by_id,
                     delegate_id, delegator_id, permission_id, school_id)
                    VALUES
                    (%s, 'school', NULL, now(), now() + interval '1 hour', NULL,
                     'pending', NULL, now(), NULL, %s, %s, 'school.view', %s)
                    """,
                    [
                        delegation_id,
                        delegate.pk,
                        self.user_a.pk,
                        self.school_a_id,
                    ],
                )
                with self.assertRaises(DatabaseError) as approval_error:
                    with transaction.atomic():
                        cursor.execute(
                            """
                            UPDATE accounts_permissiondelegation
                            SET approval_status='approved',
                                approved_by_id=%s,
                                approved_at=now()
                            WHERE id=%s
                            """,
                            [staff.pk, delegation_id],
                        )
            self.assertEqual(approval_error.exception.__cause__.sqlstate, "23514")

    def test_database_rejects_invalid_individual_permission_scope(self) -> None:
        with transaction.atomic():
            set_current_tenant(self.school_a_id)
            with self.assertRaises(DatabaseError) as scope_error:
                with transaction.atomic():
                    with connection.cursor() as cursor:
                        cursor.execute(
                            """
                            INSERT INTO accounts_individualpermission
                            (id, effect, scope_type, scope_id, created_at,
                             permission_id, school_id, user_id)
                            VALUES (%s, 'deny', 'class', NULL, now(),
                                    'school.view', %s, %s)
                            """,
                            [uuid.uuid4(), self.school_a_id, self.user_a.pk],
                        )
            self.assertEqual(scope_error.exception.__cause__.sqlstate, "23514")
