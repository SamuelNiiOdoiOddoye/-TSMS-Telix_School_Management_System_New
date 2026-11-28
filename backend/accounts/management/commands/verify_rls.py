"""Refuse to start the application unless PostgreSQL tenant RLS is enforced."""

from django.core.management.base import BaseCommand, CommandError
from django.db import connection

EXPECTED_TABLES = (
    "tenancy_school",
    "accounts_permissionprofile",
    "accounts_user",
    "accounts_individualpermission",
    "accounts_userresponsibility",
    "accounts_permissiondelegation",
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
                "SELECT rolsuper, rolbypassrls FROM pg_roles WHERE rolname = current_user"
            )
            role = cursor.fetchone()
            if role is None or role[0] or role[1]:
                raise CommandError(
                    "The runtime database role must be non-superuser and NOBYPASSRLS."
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
                SELECT tablename
                FROM pg_policies
                WHERE schemaname = current_schema()
                  AND policyname = 'tenant_isolation'
                  AND qual IS NOT NULL
                  AND with_check IS NOT NULL
                  AND cmd = 'ALL'
                """
            )
            policy_tables = {row[0] for row in cursor.fetchall()}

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
        no_policy = sorted(set(EXPECTED_TABLES) - policy_tables)
        if no_policy:
            raise CommandError(f"Tenant policies are missing: {', '.join(no_policy)}")
        missing_privileges = [
            name for name, privileges in table_privileges.items() if not all(privileges)
        ]
        if missing_privileges:
            raise CommandError(
                "Runtime role lacks required tenant-table privileges: "
                f"{', '.join(sorted(missing_privileges))}"
            )
        self.stdout.write(self.style.SUCCESS("PostgreSQL RLS verified for all tenant tables."))
