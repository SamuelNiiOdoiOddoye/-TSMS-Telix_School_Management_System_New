from django.db import migrations


MODEL_NAMES = ("statementupload", "statementtransaction")


def install_statement_tenant_security(apps, schema_editor):
    if schema_editor.connection.vendor != "postgresql":
        return

    app_config = apps.get_app_config("schoolops")
    models = [app_config.get_model(name) for name in MODEL_NAMES]
    with schema_editor.connection.cursor() as cursor:
        for model in models:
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
            for field in model._meta.fields:
                if (
                    not field.is_relation
                    or not (field.many_to_one or field.one_to_one)
                    or field.name == "school"
                ):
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
                    ALTER TABLE {table}
                    ADD CONSTRAINT {constraint}
                    FOREIGN KEY (school_id, {local_column})
                    REFERENCES {remote_table} (school_id, id)
                    """
                )


def remove_statement_tenant_security(apps, schema_editor):
    if schema_editor.connection.vendor != "postgresql":
        return

    app_config = apps.get_app_config("schoolops")
    models = [app_config.get_model(name) for name in reversed(MODEL_NAMES)]
    with schema_editor.connection.cursor() as cursor:
        for model in models:
            table = schema_editor.quote_name(model._meta.db_table)
            for field in model._meta.fields:
                if (
                    not field.is_relation
                    or not (field.many_to_one or field.one_to_one)
                    or field.name == "school"
                ):
                    continue
                remote = field.remote_field.model
                if not any(item.name == "school" for item in remote._meta.fields):
                    continue
                constraint = schema_editor.quote_name(
                    f"schoolops_{model._meta.model_name}_{field.name}_same_school"
                )
                cursor.execute(f"ALTER TABLE {table} DROP CONSTRAINT {constraint}")
            cursor.execute(f"DROP POLICY IF EXISTS tenant_isolation ON {table}")
            cursor.execute(f"ALTER TABLE {table} NO FORCE ROW LEVEL SECURITY")
            cursor.execute(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY")


class Migration(migrations.Migration):
    dependencies = [("schoolops", "0008_statementupload_statementtransaction_and_more")]

    operations = [
        migrations.RunPython(
            install_statement_tenant_security,
            remove_statement_tenant_security,
        )
    ]
