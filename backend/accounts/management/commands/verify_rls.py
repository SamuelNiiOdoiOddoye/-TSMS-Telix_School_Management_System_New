"""Refuse to start the application unless PostgreSQL tenant RLS is enforced."""

import re

from django.core.management.base import BaseCommand, CommandError
from django.db import connection

EXPECTED_TABLES = (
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
)
TENANT_COLUMNS = {
    "tenancy_school": "id",
    "accounts_permissionprofile": "school_id",
    "accounts_user": "school_id",
    "accounts_individualpermission": "school_id",
    "accounts_userresponsibility": "school_id",
    "accounts_permissiondelegation": "school_id",
    "records_student": "school_id",
    "records_teacher": "school_id",
    "records_subject": "school_id",
    "records_enrollment": "school_id",
    "records_payment": "school_id",
    "records_attendance": "school_id",
    "records_academicyear": "school_id",
    "records_term": "school_id",
    "records_schoolclass": "school_id",
    "records_assessment": "school_id",
    "records_expense": "school_id",
    "records_paymentcandidate": "school_id",
    "records_auditevent": "school_id",
}
PERMISSION_ASSIGNMENT_EXPRESSION = """
EXISTS (
    SELECT 1
    FROM accounts_permissionprofile profile
    WHERE profile.id =
          accounts_permissionprofile_permission_catalog.permissionprofile_id
      AND profile.school_id::text =
          NULLIF(current_setting('app.tenant_id', true), '')
)
"""


def _normalize_expression(expression: str | None) -> str:
    if expression is None:
        return ""
    expression = re.sub(r"::(?:text|pg_catalog\.text)\b", "", expression, flags=re.IGNORECASE)
    expression = re.sub(
        r"current_setting\('app\.tenant_id'::text,true\)",
        "current_setting('app.tenant_id',true)",
        expression,
    )
    expression = re.sub(r"''::text", "''", expression)
    return re.sub(r'[\s()"`]', "", expression).lower()


def _expected_expression(column: str) -> str:
    return _normalize_expression(
        f"{column}::text = NULLIF(current_setting('app.tenant_id', true), '')"
    )


class Command(BaseCommand):
    help = "Verify forced tenant RLS and a non-bypass, non-owner runtime role."

    def handle(self, *args, **options) -> None:
        if connection.vendor != "postgresql":
            raise CommandError(
                "Tenant RLS verification requires PostgreSQL; SQLite is not an RLS substitute."
            )
        with connection.cursor() as cursor:
            cursor.execute("SELECT current_user")
            identity = cursor.fetchone()
            if identity is None or identity[0] != "telix_app":
                raise CommandError(
                    "Runtime RLS verification must use the restricted telix_app role "
                    f"(connected as {identity[0] if identity else 'unknown'})."
                )
            cursor.execute(
                """
                SELECT rolsuper, rolbypassrls, rolinherit
                FROM pg_roles
                WHERE rolname = current_user
                """
            )
            role = cursor.fetchone()
            if role is None or role[0] or role[1] or role[2]:
                raise CommandError(
                    "The runtime database role must be non-superuser, NOBYPASSRLS, and NOINHERIT."
                )
            cursor.execute(
                """
                WITH RECURSIVE role_membership(role_oid, role_name, rolsuper, rolbypassrls) AS (
                    SELECT role.oid, role.rolname, role.rolsuper, role.rolbypassrls
                    FROM pg_roles role
                    WHERE role.rolname = current_user
                    UNION
                    SELECT granted.oid, granted.rolname, granted.rolsuper, granted.rolbypassrls
                    FROM pg_auth_members membership
                    JOIN pg_roles member ON member.oid = membership.member
                    JOIN pg_roles granted ON granted.oid = membership.roleid
                    JOIN role_membership membership_root
                      ON membership_root.role_oid = membership.member
                )
                SELECT role_name, rolsuper, rolbypassrls
                FROM role_membership
                WHERE role_name <> current_user
                """
            )
            memberships = cursor.fetchall()
            if memberships:
                privileged = [
                    name
                    for name, superuser, bypass in memberships
                    if superuser or bypass or name in {"telix_migrator", "postgres"}
                ]
                if privileged:
                    raise CommandError(
                        "The runtime role is a member of privileged roles: "
                        f"{', '.join(sorted(privileged))}"
                    )

            cursor.execute(
                """
                SELECT c.relname, c.relrowsecurity, c.relforcerowsecurity,
                       owner.rolname = current_user AS owned_by_runtime
                FROM pg_class AS c
                JOIN pg_namespace AS n ON n.oid = c.relnamespace
                JOIN pg_roles AS owner ON owner.oid = c.relowner
                WHERE n.nspname = current_schema()
                  AND c.relname::text = ANY(%s)
                """,
                [list(EXPECTED_TABLES)],
            )
            table_state = {row[0]: row[1:] for row in cursor.fetchall()}
            cursor.execute(
                """
                SELECT c.relname,
                       has_table_privilege(current_user, c.oid, 'SELECT'),
                       has_table_privilege(current_user, c.oid, 'INSERT'),
                       has_table_privilege(current_user, c.oid, 'UPDATE'),
                       has_table_privilege(current_user, c.oid, 'DELETE')
                FROM pg_class c
                JOIN pg_namespace n ON n.oid = c.relnamespace
                WHERE n.nspname = current_schema()
                  AND c.relname::text = ANY(%s)
                """,
                [list(EXPECTED_TABLES)],
            )
            table_privileges = {row[0]: row[1:] for row in cursor.fetchall()}
            cursor.execute(
                """
                SELECT c.relname,
                       has_sequence_privilege(current_user, c.oid, 'USAGE'),
                       has_sequence_privilege(current_user, c.oid, 'SELECT')
                FROM pg_class c
                JOIN pg_namespace n ON n.oid = c.relnamespace
                WHERE n.nspname = current_schema()
                  AND c.relkind = 'S'
                """
            )
            sequence_privileges = cursor.fetchall()
            cursor.execute(
                """
                SELECT tablename, policyname, permissive, roles, cmd, qual, with_check
                FROM pg_policies
                WHERE schemaname = current_schema()
                  AND tablename = ANY(%s)
                """,
                [list(EXPECTED_TABLES)],
            )
            policies = cursor.fetchall()

        missing = sorted(set(EXPECTED_TABLES) - table_state.keys())
        if missing:
            raise CommandError(f"Tenant tables are missing: {', '.join(missing)}")
        unenforced = [
            name for name, state in table_state.items() if not state[0] or not state[1] or state[2]
        ]
        if unenforced:
            raise CommandError(
                "RLS must be enabled and forced, with a separate non-owning app role; "
                f"invalid tables: {', '.join(sorted(unenforced))}"
            )
        policies_by_table = {}
        for policy in policies:
            policies_by_table.setdefault(policy[0], []).append(policy[1:])
        invalid_policies = []
        for table_name in EXPECTED_TABLES:
            table_policies = policies_by_table.get(table_name, [])
            if len(table_policies) != 1:
                invalid_policies.append(table_name)
                continue
            name, permissive, roles, command, using, with_check = table_policies[0]
            expected = (
                _normalize_expression(PERMISSION_ASSIGNMENT_EXPRESSION)
                if table_name == "accounts_permissionprofile_permission_catalog"
                else _expected_expression(TENANT_COLUMNS[table_name])
            )
            if (
                name != "tenant_isolation"
                or permissive != "PERMISSIVE"
                or [role.lower() for role in roles] != ["public"]
                or command != "ALL"
                or _normalize_expression(using) != expected
                or _normalize_expression(with_check) != expected
            ):
                invalid_policies.append(table_name)
        if invalid_policies:
            raise CommandError(
                "Tenant RLS policies are missing, broadened, or supplemented by additional "
                f"policies: {', '.join(sorted(invalid_policies))}"
            )
        missing_privileges = [
            name for name, privileges in table_privileges.items() if not all(privileges)
        ]
        if missing_privileges:
            raise CommandError(
                "Runtime role lacks required tenant-table privileges: "
                f"{', '.join(sorted(missing_privileges))}"
            )
        missing_sequences = [
            name for name, usage, select in sequence_privileges if not usage or not select
        ]
        if missing_sequences:
            raise CommandError(
                "Runtime role lacks required sequence privileges: "
                f"{', '.join(sorted(missing_sequences))}"
            )
        self.stdout.write(self.style.SUCCESS("PostgreSQL RLS verified for all tenant tables."))
