from django.db import migrations


def enable_rls(_apps, schema_editor):
    if schema_editor.connection.vendor != "postgresql":
        return
    with schema_editor.connection.cursor() as cursor:
        cursor.execute("ALTER TABLE records_auditevent ENABLE ROW LEVEL SECURITY")
        cursor.execute("ALTER TABLE records_auditevent FORCE ROW LEVEL SECURITY")
        cursor.execute(
            "CREATE POLICY tenant_isolation ON records_auditevent USING (school_id = NULLIF(current_setting('app.tenant_id', true), '')::uuid) WITH CHECK (school_id = NULLIF(current_setting('app.tenant_id', true), '')::uuid)"
        )


class Migration(migrations.Migration):
    dependencies = [("records", "0008_auditevent")]
    operations = [migrations.RunPython(enable_rls, migrations.RunPython.noop)]
