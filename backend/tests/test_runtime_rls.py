"""PostgreSQL runtime-role RLS tests using the actual telix_app connection."""

from __future__ import annotations

import os
import unittest
import uuid

import psycopg


@unittest.skipUnless(os.environ.get("TELIX_RUNTIME_RLS_DSN"), "Requires telix_app PostgreSQL DSN")
class RuntimeRoleRLSTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.dsn = os.environ["TELIX_RUNTIME_RLS_DSN"]
        cls.school_a = uuid.uuid4()
        cls.school_b = uuid.uuid4()
        cls.profile_a = uuid.uuid4()
        cls.profile_b = uuid.uuid4()

    def connect(self):
        return psycopg.connect(self.dsn)

    def set_tenant(self, connection, tenant_id: uuid.UUID | None) -> None:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT set_config('app.tenant_id', %s, true)",
                ["" if tenant_id is None else str(tenant_id)],
            )

    def test_runtime_role_identity_and_privilege_attributes(self) -> None:
        with self.connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute("SELECT current_user")
                self.assertEqual(cursor.fetchone()[0], "telix_app")
                cursor.execute(
                    "SELECT rolsuper, rolbypassrls FROM pg_roles WHERE rolname = current_user"
                )
                superuser, bypass = cursor.fetchone()
                self.assertFalse(superuser)
                self.assertFalse(bypass)
                cursor.execute(
                    """
                    SELECT granted.rolname
                    FROM pg_auth_members membership
                    JOIN pg_roles member ON member.oid = membership.member
                    JOIN pg_roles granted ON granted.oid = membership.roleid
                    WHERE member.rolname = current_user
                    """
                )
                memberships = [row[0] for row in cursor.fetchall()]
                self.assertEqual(memberships, [])
                cursor.execute(
                    """
                    SELECT c.relname, pg_get_userbyid(c.relowner),
                           c.relrowsecurity, c.relforcerowsecurity
                    FROM pg_class c
                    JOIN pg_namespace n ON n.oid = c.relnamespace
                    WHERE n.nspname = 'public'
                      AND c.relname = ANY(%s)
                    """,
                    [
                        [
                            "tenancy_school",
                            "accounts_permissionprofile",
                            "accounts_user",
                            "accounts_individualpermission",
                            "accounts_userresponsibility",
                            "accounts_permissiondelegation",
                            "accounts_permissionprofile_permission_catalog",
                            "records_student",
                            "records_teacher",
                            "records_subject",
                            "records_enrollment",
                            "records_payment",
                            "records_attendance",
                            "records_academicyear",
                            "records_term",
                            "records_schoolclass",
                            "records_assessment",
                            "records_expense",
                            "records_paymentcandidate",
                            "records_auditevent",
                        ]
                    ],
                )
                rows = cursor.fetchall()
                expected_tables = {
                    "tenancy_school",
                    "accounts_permissionprofile",
                    "accounts_user",
                    "accounts_individualpermission",
                    "accounts_userresponsibility",
                    "accounts_permissiondelegation",
                    "accounts_permissionprofile_permission_catalog",
                    "records_student",
                    "records_teacher",
                    "records_subject",
                    "records_enrollment",
                    "records_payment",
                    "records_attendance",
                    "records_academicyear",
                    "records_term",
                    "records_schoolclass",
                    "records_assessment",
                    "records_expense",
                    "records_paymentcandidate",
                    "records_auditevent",
                }
                actual_tables = {row[0] for row in rows}
                self.assertEqual(actual_tables, expected_tables)
                for _table, owner, rls, forced in rows:
                    self.assertNotEqual(owner, "telix_app")
                    self.assertTrue(rls)
                    self.assertTrue(forced)

    def test_missing_invalid_and_cross_tenant_contexts_fail_closed(self) -> None:
        with self.connect() as connection:
            with connection.transaction():
                self.set_tenant(connection, None)
                with connection.cursor() as cursor:
                    cursor.execute("SELECT count(*) FROM tenancy_school")
                    self.assertEqual(cursor.fetchone()[0], 0)

                self.set_tenant(connection, uuid.uuid4())
                with connection.cursor() as cursor:
                    cursor.execute("SELECT count(*) FROM tenancy_school")
                    self.assertEqual(cursor.fetchone()[0], 0)
                with connection.cursor() as cursor:
                    cursor.execute(
                        "SELECT set_config('app.tenant_id', %s, true)",
                        ["not-a-valid-uuid"],
                    )
                    cursor.execute("SELECT count(*) FROM tenancy_school")
                    self.assertEqual(cursor.fetchone()[0], 0)

    def test_cross_tenant_update_delete_and_insert_are_denied_for_protected_tables(self) -> None:
        operations = (
            (
                "tenancy_school",
                "UPDATE tenancy_school SET name='Forged' WHERE id=%s",
                "DELETE FROM tenancy_school WHERE id=%s",
            ),
            (
                "accounts_permissionprofile",
                "UPDATE accounts_permissionprofile SET name='Forged' WHERE school_id=%s",
                "DELETE FROM accounts_permissionprofile WHERE school_id=%s",
            ),
            (
                "accounts_user",
                "UPDATE accounts_user SET first_name='Forged' WHERE school_id=%s",
                "DELETE FROM accounts_user WHERE school_id=%s",
            ),
            (
                "accounts_individualpermission",
                "UPDATE accounts_individualpermission SET effect='deny' WHERE school_id=%s",
                "DELETE FROM accounts_individualpermission WHERE school_id=%s",
            ),
            (
                "accounts_userresponsibility",
                "UPDATE accounts_userresponsibility SET position='forged' WHERE school_id=%s",
                "DELETE FROM accounts_userresponsibility WHERE school_id=%s",
            ),
            (
                "accounts_permissiondelegation",
                "UPDATE accounts_permissiondelegation SET revoked_at=now() WHERE school_id=%s",
                "DELETE FROM accounts_permissiondelegation WHERE school_id=%s",
            ),
            (
                "accounts_permissionprofile_permission_catalog",
                "UPDATE accounts_permissionprofile_permission_catalog SET permission_id='system.manage' "
                "WHERE permissionprofile_id IN "
                "(SELECT id FROM accounts_permissionprofile WHERE school_id=%s)",
                "DELETE FROM accounts_permissionprofile_permission_catalog "
                "WHERE permissionprofile_id IN "
                "(SELECT id FROM accounts_permissionprofile WHERE school_id=%s)",
            ),
        )
        with self.connect() as connection:
            self.set_tenant(connection, self.school_a)
            with connection.cursor() as cursor:
                for table_name, update_sql, delete_sql in operations:
                    cursor.execute(update_sql, [self.school_b])
                    self.assertEqual(cursor.rowcount, 0)
                    cursor.execute(delete_sql, [self.school_b])
                    self.assertEqual(cursor.rowcount, 0)
            with self.connect() as insert_connection:
                self.set_tenant(insert_connection, self.school_a)
                try:
                    with insert_connection.transaction():
                        with insert_connection.cursor() as cursor:
                            cursor.execute(
                                "INSERT INTO accounts_individualpermission "
                                "(id, effect, scope_type, scope_id, created_at, permission_id, "
                                "school_id, user_id) "
                                "VALUES (%s, %s, %s, NULL, now(), %s, %s, %s)",
                                [
                                    uuid.uuid4(),
                                    "deny",
                                    "school",
                                    "school.view",
                                    self.school_b,
                                    uuid.uuid4(),
                                ],
                            )
                except psycopg.errors.InsufficientPrivilege as exc:
                    self.assertEqual(exc.sqlstate, "42501")

    def test_cross_tenant_reads_and_writes_are_rejected(self) -> None:
        with self.connect() as connection:
            connection.autocommit = False
            with connection.transaction():
                self.set_tenant(connection, self.school_a)
                with connection.cursor() as cursor:
                    cursor.execute(
                        "INSERT INTO tenancy_school (id, name, slug, created_at) VALUES (%s, %s, %s, now())",
                        [self.school_a, "Runtime Tenant A", f"runtime-a-{self.school_a.hex[:8]}"],
                    )
                    cursor.execute(
                        "INSERT INTO accounts_permissionprofile "
                        "(id, name, access_category, created_at, school_id) "
                        "VALUES (%s, %s, %s, now(), %s)",
                        [
                            self.profile_a,
                            "Runtime A",
                            "school_administrator",
                            self.school_a,
                        ],
                    )
                    cursor.execute(
                        "INSERT INTO accounts_permissionprofile_permission_catalog "
                        "(permissionprofile_id, permission_id) VALUES (%s, %s)",
                        [self.profile_a, "school.view"],
                    )
            with connection.transaction():
                self.set_tenant(connection, self.school_b)
                with connection.cursor() as cursor:
                    cursor.execute(
                        "INSERT INTO tenancy_school (id, name, slug, created_at) VALUES (%s, %s, %s, now())",
                        [self.school_b, "Runtime Tenant B", f"runtime-b-{self.school_b.hex[:8]}"],
                    )
                    cursor.execute(
                        "INSERT INTO accounts_permissionprofile "
                        "(id, name, access_category, created_at, school_id) "
                        "VALUES (%s, %s, %s, now(), %s)",
                        [
                            self.profile_b,
                            "Runtime B",
                            "school_administrator",
                            self.school_b,
                        ],
                    )
                    cursor.execute(
                        "INSERT INTO accounts_permissionprofile_permission_catalog "
                        "(permissionprofile_id, permission_id) VALUES (%s, %s)",
                        [self.profile_b, "school.view"],
                    )

            with connection.transaction():
                self.set_tenant(connection, self.school_a)
                with connection.cursor() as cursor:
                    cursor.execute("SELECT id FROM tenancy_school")
                    ids = {row[0] for row in cursor.fetchall()}
                    self.assertEqual(ids, {self.school_a})
                    cursor.execute(
                        "SELECT permissionprofile_id FROM "
                        "accounts_permissionprofile_permission_catalog"
                    )
                    self.assertEqual({row[0] for row in cursor.fetchall()}, {self.profile_a})

                with self.connect() as forged_connection:
                    self.set_tenant(forged_connection, self.school_a)
                    try:
                        with forged_connection.transaction():
                            with forged_connection.cursor() as forged_cursor:
                                forged_cursor.execute(
                                    "INSERT INTO accounts_permissionprofile "
                                    "(id, name, access_category, created_at, school_id) "
                                    "VALUES (%s, %s, %s, now(), %s)",
                                    [
                                        uuid.uuid4(),
                                        "Forged",
                                        "school_administrator",
                                        self.school_b,
                                    ],
                                )
                    except psycopg.errors.InsufficientPrivilege as exc:
                        self.assertEqual(exc.sqlstate, "42501")
                    else:
                        self.fail("Cross-tenant insert unexpectedly succeeded.")

                with self.connect() as forged_assignment:
                    self.set_tenant(forged_assignment, self.school_a)
                    try:
                        with forged_assignment.transaction():
                            with forged_assignment.cursor() as forged_cursor:
                                forged_cursor.execute(
                                    "INSERT INTO accounts_permissionprofile_permission_catalog "
                                    "(permissionprofile_id, permission_id) VALUES (%s, %s)",
                                    [self.profile_b, "school.view"],
                                )
                    except psycopg.errors.InsufficientPrivilege as exc:
                        self.assertEqual(exc.sqlstate, "42501")
                    else:
                        self.fail("Cross-tenant permission assignment unexpectedly succeeded.")

                with self.connect() as update_connection:
                    self.set_tenant(update_connection, self.school_a)
                    try:
                        with update_connection.transaction():
                            with update_connection.cursor() as update_cursor:
                                update_cursor.execute(
                                    "UPDATE accounts_permissionprofile "
                                    "SET name = 'Moved by forged runtime' "
                                    "WHERE id = %s",
                                    [self.profile_b],
                                )
                                if update_cursor.rowcount != 0:
                                    self.fail("Cross-tenant update unexpectedly succeeded.")
                    except psycopg.errors.InsufficientPrivilege as exc:
                        self.assertEqual(exc.sqlstate, "42501")
