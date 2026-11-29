"""Seed explicit permission codes consumed by V1 operational APIs."""

from django.db import migrations


PERMISSIONS = {
    "school.manage": "Manage school configuration and branches",
    "staff.view": "View staff and employment records",
    "staff.manage": "Manage staff and employment records",
    "admissions.view": "View admission applications",
    "admissions.manage": "Manage admission applications",
    "academics.view": "View academic years, classes, subjects, and enrollment",
    "attendance.view": "View attendance records",
    "assessments.view": "View assessments and results",
    "assessments.manage": "Manage assessments and results",
    "documents.view": "View secure document metadata",
    "documents.manage": "Manage secure document metadata",
    "audit.view": "View append-only audit records",
    "devices.view": "View registered devices and authorizations",
    "devices.manage": "Manage devices and offline authorizations",
    "backups.view": "View backup metadata",
}


def add_permissions(apps, schema_editor):
    Permission = apps.get_model("accounts", "Permission")
    database = schema_editor.connection.alias
    for code, label in PERMISSIONS.items():
        Permission.objects.using(database).get_or_create(code=code, defaults={"label": label})


class Migration(migrations.Migration):
    dependencies = [("accounts", "0009_database_delegation_authority")]

    operations = [migrations.RunPython(add_permissions, migrations.RunPython.noop)]
