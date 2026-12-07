"""Apply tenant RLS to all permission-foundation tables."""

from django.db import migrations


TENANT_TABLES = (
    ("accounts_individualpermission", "school_id"),
    ("accounts_userresponsibility", "school_id"),
    ("accounts_permissiondelegation", "school_id"),
)


def enable_permission_rls(apps, schema_editor):
    if schema_editor.connection.vendor != "postgresql":
        return
    with schema_editor.connection.cursor() as cursor:
        for table_name, tenant_column in TENANT_TABLES:
            table = schema_editor.quote_name(table_name)
            column = schema_editor.quote_name(tenant_column)
            cursor.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
            cursor.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
            cursor.execute(
                f"""
                CREATE POLICY tenant_isolation ON {table}
                USING (
                    {column}::text =
                    NULLIF(current_setting('app.tenant_id', true), '')
                )
                WITH CHECK (
                    {column}::text =
                    NULLIF(current_setting('app.tenant_id', true), '')
                )
                """
            )


def disable_permission_rls(apps, schema_editor):
    if schema_editor.connection.vendor != "postgresql":
        return
    with schema_editor.connection.cursor() as cursor:
        for table_name, _tenant_column in reversed(TENANT_TABLES):
            table = schema_editor.quote_name(table_name)
            cursor.execute(f"DROP POLICY IF EXISTS tenant_isolation ON {table}")
            cursor.execute(f"ALTER TABLE {table} NO FORCE ROW LEVEL SECURITY")
            cursor.execute(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY")


class Migration(migrations.Migration):
    dependencies = [("accounts", "0003_permission_foundation")]

    operations = [migrations.RunPython(enable_permission_rls, disable_permission_rls)]
