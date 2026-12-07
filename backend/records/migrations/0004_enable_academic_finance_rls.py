from django.db import migrations


TABLES = (
    "records_academicyear",
    "records_term",
    "records_schoolclass",
    "records_assessment",
    "records_expense",
)


def enable_rls(_apps, schema_editor):
    if schema_editor.connection.vendor != "postgresql":
        return
    quote = schema_editor.quote_name
    with schema_editor.connection.cursor() as cursor:
        for table in TABLES:
            quoted = quote(table)
            cursor.execute(f"ALTER TABLE {quoted} ENABLE ROW LEVEL SECURITY")
            cursor.execute(f"ALTER TABLE {quoted} FORCE ROW LEVEL SECURITY")
            cursor.execute(f"DROP POLICY IF EXISTS tenant_isolation ON {quoted}")
            cursor.execute(
                f"CREATE POLICY tenant_isolation ON {quoted} USING (school_id = NULLIF(current_setting('app.tenant_id', true), '')::uuid) WITH CHECK (school_id = NULLIF(current_setting('app.tenant_id', true), '')::uuid)"
            )


class Migration(migrations.Migration):
    dependencies = [("records", "0003_academicyear_expense_schoolclass_term_assessment_and_more")]
    operations = [migrations.RunPython(enable_rls, migrations.RunPython.noop)]
