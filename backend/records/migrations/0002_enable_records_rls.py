from django.db import migrations


TABLES = (
    "records_student",
    "records_teacher",
    "records_subject",
    "records_enrollment",
    "records_payment",
    "records_attendance",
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
            policy = quote("tenant_isolation")
            cursor.execute(f"DROP POLICY IF EXISTS {policy} ON {quoted}")
            cursor.execute(
                f"CREATE POLICY {policy} ON {quoted} USING (school_id = NULLIF(current_setting('app.tenant_id', true), '')::uuid) WITH CHECK (school_id = NULLIF(current_setting('app.tenant_id', true), '')::uuid)"
            )


class Migration(migrations.Migration):
    dependencies = [("records", "0001_initial")]
    operations = [migrations.RunPython(enable_rls, migrations.RunPython.noop)]
