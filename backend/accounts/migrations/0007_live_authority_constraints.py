from django.db import migrations, models


def add_database_integrity(apps, schema_editor):
    if schema_editor.connection.vendor != "postgresql":
        return
    cursor = schema_editor.connection.cursor()
    cursor.execute(
        """
        CREATE OR REPLACE FUNCTION enforce_permission_profile_category()
        RETURNS trigger AS $$
        BEGIN
            IF NEW.permission_profile_id IS NOT NULL THEN
                IF NOT EXISTS (
                    SELECT 1
                    FROM accounts_permissionprofile profile
                    WHERE profile.id = NEW.permission_profile_id
                      AND profile.school_id = NEW.school_id
                      AND profile.access_category = NEW.access_category
                ) THEN
                    RAISE EXCEPTION 'permission profile is incompatible with the account'
                        USING ERRCODE = '23514';
                END IF;
            END IF;
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;
        """
    )
    cursor.execute("DROP TRIGGER IF EXISTS trg_user_permission_profile_category ON accounts_user")
    cursor.execute(
        """
        CREATE TRIGGER trg_user_permission_profile_category
        BEFORE INSERT OR UPDATE OF school_id, access_category, permission_profile_id
        ON accounts_user
        FOR EACH ROW EXECUTE FUNCTION enforce_permission_profile_category()
        """
    )
    cursor.execute(
        """
        CREATE OR REPLACE FUNCTION enforce_responsibility_profile_category()
        RETURNS trigger AS $$
        BEGIN
            IF NEW.profile_id IS NOT NULL THEN
                IF NOT EXISTS (
                    SELECT 1
                    FROM accounts_permissionprofile profile
                    JOIN accounts_user account ON account.id = NEW.user_id
                    WHERE profile.id = NEW.profile_id
                      AND profile.school_id = NEW.school_id
                      AND profile.access_category = account.access_category
                      AND account.school_id = NEW.school_id
                ) THEN
                    RAISE EXCEPTION 'responsibility profile is incompatible with the account'
                        USING ERRCODE = '23514';
                END IF;
            END IF;
            IF NEW.valid_until IS NOT NULL AND NEW.valid_until < NEW.valid_from THEN
                RAISE EXCEPTION 'responsibility end precedes start'
                    USING ERRCODE = '23514';
            END IF;
            IF NEW.scope_type <> 'school' AND NEW.scope_id IS NULL THEN
                RAISE EXCEPTION 'scoped responsibility requires scope_id'
                    USING ERRCODE = '23514';
            END IF;
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;
        """
    )
    cursor.execute(
        "DROP TRIGGER IF EXISTS trg_responsibility_profile_category ON accounts_userresponsibility"
    )
    cursor.execute(
        """
        CREATE TRIGGER trg_responsibility_profile_category
        BEFORE INSERT OR UPDATE
        ON accounts_userresponsibility
        FOR EACH ROW EXECUTE FUNCTION enforce_responsibility_profile_category()
        """
    )

    cursor.execute(
        """
        DROP POLICY IF EXISTS tenant_isolation ON
        accounts_permissionprofile_permission_catalog
        """
    )
    cursor.execute(
        """
        CREATE POLICY tenant_isolation ON
        accounts_permissionprofile_permission_catalog
        USING (
            EXISTS (
                SELECT 1
                FROM accounts_permissionprofile profile
                WHERE profile.id = permissionprofile_id
                  AND profile.school_id::text =
                      NULLIF(current_setting('app.tenant_id', true), '')
            )
        )
        WITH CHECK (
            EXISTS (
                SELECT 1
                FROM accounts_permissionprofile profile
                WHERE profile.id = permissionprofile_id
                  AND profile.school_id::text =
                      NULLIF(current_setting('app.tenant_id', true), '')
            )
        )
        """
    )


def remove_database_integrity(apps, schema_editor):
    if schema_editor.connection.vendor != "postgresql":
        return
    cursor = schema_editor.connection.cursor()
    cursor.execute("DROP TRIGGER IF EXISTS trg_user_permission_profile_category ON accounts_user")
    cursor.execute(
        "DROP TRIGGER IF EXISTS trg_responsibility_profile_category ON accounts_userresponsibility"
    )
    cursor.execute("DROP FUNCTION IF EXISTS enforce_permission_profile_category()")
    cursor.execute("DROP FUNCTION IF EXISTS enforce_responsibility_profile_category()")


class Migration(migrations.Migration):
    dependencies = [("accounts", "0006_cross_school_database_integrity")]

    operations = [
        migrations.AddField(
            model_name="permission",
            name="is_delegable",
            field=models.BooleanField(default=True),
        ),
        migrations.RemoveConstraint(
            model_name="individualpermission",
            name="uniq_permission_override",
        ),
        migrations.AddConstraint(
            model_name="individualpermission",
            constraint=models.UniqueConstraint(
                fields=("school", "user", "permission", "scope_type", "scope_id"),
                name="uniq_permission_override",
                nulls_distinct=False,
            ),
        ),
        migrations.AddConstraint(
            model_name="userresponsibility",
            constraint=models.CheckConstraint(
                condition=(
                    models.Q(valid_until__isnull=True)
                    | models.Q(valid_until__gte=models.F("valid_from"))
                ),
                name="chk_responsibility_valid_range",
            ),
        ),
        migrations.RunPython(add_database_integrity, remove_database_integrity),
    ]
