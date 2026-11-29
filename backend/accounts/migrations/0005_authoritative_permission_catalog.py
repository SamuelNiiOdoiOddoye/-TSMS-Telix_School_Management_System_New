"""Move legacy profile assignments to the relational catalogue without data loss."""

from django.db import migrations, models


KNOWN_PERMISSIONS = {
    "accounts.manage": "Manage accounts",
    "school.view": "View school",
    "students.view": "View students",
    "students.manage": "Manage students",
    "academics.manage": "Manage academics",
    "attendance.manage": "Manage attendance",
    "finance.view": "View finance",
    "finance.manage": "Manage finance",
    "reports.export": "Export reports",
    "system.manage": "Manage system",
}


def migrate_profile_assignments(apps, schema_editor):
    if schema_editor.connection.vendor == "postgresql":
        schema_editor.execute("ALTER TABLE accounts_permissionprofile DISABLE ROW LEVEL SECURITY")
    try:
        Permission = apps.get_model("accounts", "Permission")
        PermissionProfile = apps.get_model("accounts", "PermissionProfile")
        database = schema_editor.connection.alias
        for profile in PermissionProfile.objects.using(database).all().iterator():
            codes = profile.permissions
            if not isinstance(codes, list) or not all(
                isinstance(code, str) and code for code in codes
            ):
                raise RuntimeError(
                    f"Profile {profile.pk} has malformed legacy permission assignments."
                )
            assigned = []
            for code in codes:
                if len(code) > 100:
                    raise RuntimeError(
                        f"Profile {profile.pk} has a permission code longer than 100 characters."
                    )
                permission, _ = Permission.objects.using(database).get_or_create(
                    code=code,
                    defaults={"label": KNOWN_PERMISSIONS.get(code, code)},
                )
                assigned.append(permission)
            profile.permission_catalog.set(assigned)
    finally:
        if schema_editor.connection.vendor == "postgresql":
            schema_editor.execute(
                "ALTER TABLE accounts_permissionprofile ENABLE ROW LEVEL SECURITY"
            )
            schema_editor.execute("ALTER TABLE accounts_permissionprofile FORCE ROW LEVEL SECURITY")


def restore_profile_assignments(apps, schema_editor):
    if schema_editor.connection.vendor == "postgresql":
        schema_editor.execute("ALTER TABLE accounts_permissionprofile DISABLE ROW LEVEL SECURITY")
    try:
        PermissionProfile = apps.get_model("accounts", "PermissionProfile")
        database = schema_editor.connection.alias
        for profile in PermissionProfile.objects.using(database).all().iterator():
            profile.permissions = list(
                profile.permission_catalog.using(database).values_list("code", flat=True)
            )
            profile.save(using=database, update_fields=["permissions"])
    finally:
        if schema_editor.connection.vendor == "postgresql":
            schema_editor.execute(
                "ALTER TABLE accounts_permissionprofile ENABLE ROW LEVEL SECURITY"
            )
            schema_editor.execute("ALTER TABLE accounts_permissionprofile FORCE ROW LEVEL SECURITY")


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0004_permission_foundation_rls"),
    ]

    operations = [
        migrations.RemoveConstraint(
            model_name="individualpermission",
            name="uniq_permission_override",
        ),
        migrations.RemoveConstraint(
            model_name="userresponsibility",
            name="uniq_user_responsibility",
        ),
        migrations.AddField(
            model_name="permissiondelegation",
            name="approval_status",
            field=models.CharField(
                choices=[
                    ("pending", "Pending"),
                    ("approved", "Approved"),
                    ("rejected", "Rejected"),
                ],
                default="pending",
                max_length=12,
            ),
        ),
        migrations.AddField(
            model_name="permissiondelegation",
            name="approved_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.RunPython(migrate_profile_assignments, restore_profile_assignments),
        migrations.RemoveField(
            model_name="permissionprofile",
            name="permissions",
        ),
        migrations.AddConstraint(
            model_name="individualpermission",
            constraint=models.UniqueConstraint(
                fields=("school", "user", "permission", "effect", "scope_type", "scope_id"),
                name="uniq_permission_override",
                nulls_distinct=False,
            ),
        ),
        migrations.AddConstraint(
            model_name="permissiondelegation",
            constraint=models.CheckConstraint(
                condition=(
                    models.Q(
                        approval_status="pending",
                        approved_by__isnull=True,
                        approved_at__isnull=True,
                    )
                    | models.Q(
                        approval_status__in=["approved", "rejected"],
                        approved_by__isnull=False,
                        approved_at__isnull=False,
                    )
                ),
                name="chk_delegation_approval_state",
            ),
        ),
        migrations.AddConstraint(
            model_name="permissiondelegation",
            constraint=models.CheckConstraint(
                condition=~models.Q(delegator=models.F("delegate")),
                name="chk_delegation_distinct_users",
            ),
        ),
        migrations.AddConstraint(
            model_name="userresponsibility",
            constraint=models.UniqueConstraint(
                fields=("school", "user", "position", "scope_type", "scope_id"),
                name="uniq_user_responsibility",
                nulls_distinct=False,
            ),
        ),
    ]
