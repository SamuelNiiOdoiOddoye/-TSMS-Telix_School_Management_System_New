import django.db.models.deletion
import django.utils.timezone
import uuid
from django.db import migrations, models


KNOWN_PERMISSIONS = (
    ("accounts.manage", "Manage accounts"),
    ("school.view", "View school"),
    ("students.view", "View students"),
    ("students.manage", "Manage students"),
    ("academics.manage", "Manage academics"),
    ("attendance.manage", "Manage attendance"),
    ("finance.view", "View finance"),
    ("finance.manage", "Manage finance"),
    ("reports.export", "Export reports"),
    ("system.manage", "Manage system"),
)


def populate_permission_catalog(apps, schema_editor):
    Permission = apps.get_model("accounts", "Permission")
    PermissionProfile = apps.get_model("accounts", "PermissionProfile")
    for code, label in KNOWN_PERMISSIONS:
        permission, _ = Permission.objects.get_or_create(code=code, defaults={"label": label})
    for profile in PermissionProfile.objects.all():
        for code in profile.permissions or []:
            permission = Permission.objects.filter(code=code).first()
            if permission is not None:
                profile.permission_catalog.add(permission)


class Migration(migrations.Migration):
    dependencies = [("accounts", "0002_enable_tenant_rls")]

    operations = [
        migrations.CreateModel(
            name="Permission",
            fields=[
                ("code", models.CharField(max_length=100, primary_key=True, serialize=False)),
                ("label", models.CharField(max_length=180)),
                ("description", models.TextField(blank=True)),
            ],
        ),
        migrations.AddField(
            model_name="permissionprofile",
            name="permission_catalog",
            field=models.ManyToManyField(
                blank=True, related_name="profiles", to="accounts.permission"
            ),
        ),
        migrations.CreateModel(
            name="IndividualPermission",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4, editable=False, primary_key=True, serialize=False
                    ),
                ),
                (
                    "effect",
                    models.CharField(choices=[("grant", "Grant"), ("deny", "Deny")], max_length=8),
                ),
                (
                    "scope_type",
                    models.CharField(
                        choices=[
                            ("school", "Entire school"),
                            ("branch", "Branch"),
                            ("department", "Department"),
                            ("class", "Class"),
                            ("subject", "Subject"),
                            ("other", "Other organizational unit"),
                        ],
                        default="school",
                        max_length=16,
                    ),
                ),
                ("scope_id", models.UUIDField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                (
                    "permission",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT, to="accounts.permission"
                    ),
                ),
                (
                    "school",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="permission_overrides",
                        to="tenancy.school",
                    ),
                ),
                (
                    "user",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="permission_overrides",
                        to="accounts.user",
                    ),
                ),
            ],
            options={
                "constraints": [
                    models.UniqueConstraint(
                        fields=("school", "user", "permission", "effect", "scope_type", "scope_id"),
                        name="uniq_permission_override",
                    )
                ]
            },
        ),
        migrations.CreateModel(
            name="UserResponsibility",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4, editable=False, primary_key=True, serialize=False
                    ),
                ),
                ("position", models.CharField(max_length=80)),
                ("custom_position", models.CharField(blank=True, max_length=120)),
                (
                    "scope_type",
                    models.CharField(
                        choices=[
                            ("school", "Entire school"),
                            ("branch", "Branch"),
                            ("department", "Department"),
                            ("class", "Class"),
                            ("subject", "Subject"),
                            ("other", "Other organizational unit"),
                        ],
                        default="school",
                        max_length=16,
                    ),
                ),
                ("scope_id", models.UUIDField(blank=True, null=True)),
                ("valid_from", models.DateField()),
                ("valid_until", models.DateField(blank=True, null=True)),
                (
                    "profile",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="responsibilities",
                        to="accounts.permissionprofile",
                    ),
                ),
                (
                    "school",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="responsibilities",
                        to="tenancy.school",
                    ),
                ),
                (
                    "user",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="responsibilities",
                        to="accounts.user",
                    ),
                ),
            ],
            options={
                "constraints": [
                    models.UniqueConstraint(
                        fields=("school", "user", "position", "scope_type", "scope_id"),
                        name="uniq_user_responsibility",
                    )
                ]
            },
        ),
        migrations.CreateModel(
            name="PermissionDelegation",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4, editable=False, primary_key=True, serialize=False
                    ),
                ),
                (
                    "scope_type",
                    models.CharField(
                        choices=[
                            ("school", "Entire school"),
                            ("branch", "Branch"),
                            ("department", "Department"),
                            ("class", "Class"),
                            ("subject", "Subject"),
                            ("other", "Other organizational unit"),
                        ],
                        default="school",
                        max_length=16,
                    ),
                ),
                ("scope_id", models.UUIDField(blank=True, null=True)),
                ("valid_from", models.DateTimeField()),
                ("expires_at", models.DateTimeField()),
                ("revoked_at", models.DateTimeField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                (
                    "approved_by",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="delegations_approved",
                        to="accounts.user",
                    ),
                ),
                (
                    "delegate",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="delegations_received",
                        to="accounts.user",
                    ),
                ),
                (
                    "delegator",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="delegations_given",
                        to="accounts.user",
                    ),
                ),
                (
                    "permission",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT, to="accounts.permission"
                    ),
                ),
                (
                    "school",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="delegations",
                        to="tenancy.school",
                    ),
                ),
            ],
            options={
                "constraints": [
                    models.CheckConstraint(
                        condition=models.Q(expires_at__gt=models.F("valid_from")),
                        name="chk_delegation_expiry_after_start",
                    )
                ]
            },
        ),
        migrations.RunPython(populate_permission_catalog, migrations.RunPython.noop),
    ]
