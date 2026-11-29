"""Force tenant isolation and same-school foreign keys on school operations data."""

from django.db import migrations


def install_policies_and_constraints(apps, schema_editor):
    if schema_editor.connection.vendor == "sqlite":
        schema_editor.execute(
            """
            CREATE TRIGGER schoolops_audit_no_update
            BEFORE UPDATE ON schoolops_auditrecord
            BEGIN
                SELECT RAISE(ABORT, 'audit records are append-only');
            END
            """
        )
        schema_editor.execute(
            """
            CREATE TRIGGER schoolops_audit_no_delete
            BEFORE DELETE ON schoolops_auditrecord
            BEGIN
                SELECT RAISE(ABORT, 'audit records are append-only');
            END
            """
        )
        return
    if schema_editor.connection.vendor != "postgresql":
        return

    tenant_models = list(apps.get_app_config("schoolops").get_models())
    with schema_editor.connection.cursor() as cursor:
        for model in tenant_models:
            table = schema_editor.quote_name(model._meta.db_table)
            cursor.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
            cursor.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
            cursor.execute(
                f"""
                CREATE POLICY tenant_isolation ON {table}
                USING (
                    school_id::text =
                    NULLIF(current_setting('app.tenant_id', true), '')
                )
                WITH CHECK (
                    school_id::text =
                    NULLIF(current_setting('app.tenant_id', true), '')
                )
                """
            )

        for model in tenant_models:
            local_table = schema_editor.quote_name(model._meta.db_table)
            for field in model._meta.fields:
                if not field.is_relation or not field.many_to_one or field.name == "school":
                    continue
                remote = field.remote_field.model
                if not any(item.name == "school" for item in remote._meta.fields):
                    continue
                remote_table = schema_editor.quote_name(remote._meta.db_table)
                constraint = schema_editor.quote_name(
                    f"schoolops_{model._meta.model_name}_{field.name}_same_school"
                )
                local_column = schema_editor.quote_name(field.column)
                cursor.execute(
                    f"""
                    ALTER TABLE {local_table}
                    ADD CONSTRAINT {constraint}
                    FOREIGN KEY (school_id, {local_column})
                    REFERENCES {remote_table} (school_id, id)
                    """
                )

        cursor.execute(
            """
            CREATE OR REPLACE FUNCTION prevent_schoolops_audit_mutation()
            RETURNS trigger AS $$
            BEGIN
                RAISE EXCEPTION 'audit records are append-only'
                    USING ERRCODE = '55000';
            END;
            $$ LANGUAGE plpgsql
            """
        )
        cursor.execute(
            """
            CREATE TRIGGER schoolops_audit_append_only
            BEFORE UPDATE OR DELETE ON schoolops_auditrecord
            FOR EACH ROW EXECUTE FUNCTION prevent_schoolops_audit_mutation()
            """
        )


def remove_policies_and_constraints(apps, schema_editor):
    if schema_editor.connection.vendor == "sqlite":
        schema_editor.execute("DROP TRIGGER IF EXISTS schoolops_audit_no_update")
        schema_editor.execute("DROP TRIGGER IF EXISTS schoolops_audit_no_delete")
        return
    if schema_editor.connection.vendor != "postgresql":
        return
    tenant_models = list(apps.get_app_config("schoolops").get_models())
    with schema_editor.connection.cursor() as cursor:
        cursor.execute(
            "DROP TRIGGER IF EXISTS schoolops_audit_append_only ON schoolops_auditrecord"
        )
        cursor.execute("DROP FUNCTION IF EXISTS prevent_schoolops_audit_mutation()")
        for model in reversed(tenant_models):
            local_table = schema_editor.quote_name(model._meta.db_table)
            for field in model._meta.fields:
                if not field.is_relation or not field.many_to_one or field.name == "school":
                    continue
                remote = field.remote_field.model
                if not any(item.name == "school" for item in remote._meta.fields):
                    continue
                constraint = schema_editor.quote_name(
                    f"schoolops_{model._meta.model_name}_{field.name}_same_school"
                )
                cursor.execute(f"ALTER TABLE {local_table} DROP CONSTRAINT {constraint}")
        for model in reversed(tenant_models):
            table = schema_editor.quote_name(model._meta.db_table)
            cursor.execute(f"DROP POLICY IF EXISTS tenant_isolation ON {table}")
            cursor.execute(f"ALTER TABLE {table} NO FORCE ROW LEVEL SECURITY")
            cursor.execute(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY")


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0009_database_delegation_authority"),
        ("schoolops", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(install_policies_and_constraints, remove_policies_and_constraints)
    ]
