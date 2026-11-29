"""Enforce school/user/profile consistency independently of application validation."""

from django.db import migrations


CONSTRAINTS = (
    (
        "ALTER TABLE accounts_permissionprofile ADD CONSTRAINT uq_profile_school_pk "
        "UNIQUE (school_id, id)",
    ),
    (
        "ALTER TABLE accounts_user ADD CONSTRAINT uq_user_school_pk "
        "UNIQUE (school_id, id)",
    ),
    (
        "ALTER TABLE accounts_user ADD CONSTRAINT fk_user_profile_same_school "
        "FOREIGN KEY (school_id, permission_profile_id) "
        "REFERENCES accounts_permissionprofile (school_id, id)",
    ),
    (
        "ALTER TABLE accounts_individualpermission "
        "ADD CONSTRAINT fk_override_user_same_school "
        "FOREIGN KEY (school_id, user_id) REFERENCES accounts_user (school_id, id)",
    ),
    (
        "ALTER TABLE accounts_userresponsibility "
        "ADD CONSTRAINT fk_responsibility_user_same_school "
        "FOREIGN KEY (school_id, user_id) REFERENCES accounts_user (school_id, id)",
    ),
    (
        "ALTER TABLE accounts_userresponsibility "
        "ADD CONSTRAINT fk_responsibility_profile_same_school "
        "FOREIGN KEY (school_id, profile_id) "
        "REFERENCES accounts_permissionprofile (school_id, id)",
    ),
    (
        "ALTER TABLE accounts_permissiondelegation "
        "ADD CONSTRAINT fk_delegation_delegator_same_school "
        "FOREIGN KEY (school_id, delegator_id) REFERENCES accounts_user (school_id, id)",
    ),
    (
        "ALTER TABLE accounts_permissiondelegation "
        "ADD CONSTRAINT fk_delegation_delegate_same_school "
        "FOREIGN KEY (school_id, delegate_id) REFERENCES accounts_user (school_id, id)",
    ),
    (
        "ALTER TABLE accounts_permissiondelegation "
        "ADD CONSTRAINT fk_delegation_approver_same_school "
        "FOREIGN KEY (school_id, approved_by_id) REFERENCES accounts_user (school_id, id)",
    ),
)

PERMISSION_ASSIGNMENT_TABLE = "accounts_permissionprofile_permission_catalog"
PERMISSION_ASSIGNMENT_POLICY = """
EXISTS (
    SELECT 1
    FROM accounts_permissionprofile
    WHERE accounts_permissionprofile.id =
          accounts_permissionprofile_permission_catalog.permissionprofile_id
)
"""

DROP_CONSTRAINTS = (
    "ALTER TABLE accounts_permissiondelegation DROP CONSTRAINT fk_delegation_approver_same_school",
    "ALTER TABLE accounts_permissiondelegation DROP CONSTRAINT fk_delegation_delegate_same_school",
    "ALTER TABLE accounts_permissiondelegation DROP CONSTRAINT fk_delegation_delegator_same_school",
    "ALTER TABLE accounts_userresponsibility DROP CONSTRAINT fk_responsibility_profile_same_school",
    "ALTER TABLE accounts_userresponsibility DROP CONSTRAINT fk_responsibility_user_same_school",
    "ALTER TABLE accounts_individualpermission DROP CONSTRAINT fk_override_user_same_school",
    "ALTER TABLE accounts_user DROP CONSTRAINT fk_user_profile_same_school",
    "ALTER TABLE accounts_user DROP CONSTRAINT uq_user_school_pk",
    "ALTER TABLE accounts_permissionprofile DROP CONSTRAINT uq_profile_school_pk",
)


def add_assignment_rls(apps, schema_editor):
    if schema_editor.connection.vendor != "postgresql":
        return
    table = schema_editor.quote_name(PERMISSION_ASSIGNMENT_TABLE)
    schema_editor.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
    schema_editor.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
    schema_editor.execute(
        f"CREATE POLICY tenant_isolation ON {table} "
        f"USING ({PERMISSION_ASSIGNMENT_POLICY}) "
        f"WITH CHECK ({PERMISSION_ASSIGNMENT_POLICY})"
    )


def remove_assignment_rls(apps, schema_editor):
    if schema_editor.connection.vendor != "postgresql":
        return
    table = schema_editor.quote_name(PERMISSION_ASSIGNMENT_TABLE)
    schema_editor.execute(f"DROP POLICY IF EXISTS tenant_isolation ON {table}")
    schema_editor.execute(f"ALTER TABLE {table} NO FORCE ROW LEVEL SECURITY")
    schema_editor.execute(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY")


def add_constraints(apps, schema_editor):
    if schema_editor.connection.vendor == "postgresql":
        for (statement,) in CONSTRAINTS:
            schema_editor.execute(statement)


def remove_constraints(apps, schema_editor):
    if schema_editor.connection.vendor == "postgresql":
        for statement in DROP_CONSTRAINTS:
            schema_editor.execute(statement)


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0005_authoritative_permission_catalog"),
    ]

    operations = [
        migrations.RunPython(add_assignment_rls, remove_assignment_rls),
        migrations.RunPython(add_constraints, remove_constraints),
    ]
