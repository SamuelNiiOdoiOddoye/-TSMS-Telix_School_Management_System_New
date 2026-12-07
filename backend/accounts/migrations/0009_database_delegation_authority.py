from django.db import migrations


def add_authority_check(apps, schema_editor):
    if schema_editor.connection.vendor != "postgresql":
        return
    cursor = schema_editor.connection.cursor()
    cursor.execute(
        """
        CREATE OR REPLACE FUNCTION enforce_delegation_integrity()
        RETURNS trigger AS $$
        BEGIN
            IF NEW.scope_type NOT IN ('school','branch','department','class','subject','other') THEN
                RAISE EXCEPTION 'invalid delegation scope' USING ERRCODE='23514';
            END IF;
            IF NEW.scope_type='school' AND NEW.scope_id IS NOT NULL THEN
                RAISE EXCEPTION 'school-wide delegation cannot have scope_id' USING ERRCODE='23514';
            END IF;
            IF NEW.scope_type <> 'school' AND NEW.scope_id IS NULL THEN
                RAISE EXCEPTION 'scoped delegation requires scope_id' USING ERRCODE='23514';
            END IF;
            IF NEW.approved_by_id IS NOT NULL THEN
                IF NEW.approved_by_id=NEW.delegator_id THEN
                    RAISE EXCEPTION 'delegator cannot approve own delegation' USING ERRCODE='23514';
                END IF;
                IF NEW.approved_by_id=NEW.delegate_id THEN
                    RAISE EXCEPTION 'delegate cannot approve own delegation' USING ERRCODE='23514';
                END IF;
            END IF;
            IF NEW.approved_by_id IS NOT NULL THEN
                IF NOT EXISTS (
                    SELECT 1 FROM accounts_user approver
                    WHERE approver.id=NEW.approved_by_id
                      AND approver.school_id=NEW.school_id
                      AND approver.is_active
                ) THEN
                    RAISE EXCEPTION 'approver is inactive or belongs to another school'
                        USING ERRCODE='23514';
                END IF;
            END IF;
            IF NEW.approval_status='approved'
               AND (NEW.approved_by_id IS NULL OR NEW.approved_at IS NULL) THEN
                RAISE EXCEPTION 'approved delegation requires approver and approval time'
                    USING ERRCODE='23514';
            END IF;
            IF NEW.approved_by_id IS NOT NULL
               AND NEW.approval_status='approved'
               AND NOT EXISTS (
                    WITH authority AS (
                        SELECT permission.code
                        FROM accounts_permissionprofile profile
                        JOIN accounts_permissionprofile_permission_catalog assignment
                          ON assignment.permissionprofile_id=profile.id
                        JOIN accounts_permission permission
                          ON permission.code=assignment.permission_id
                        JOIN accounts_user approver
                          ON approver.permission_profile_id=profile.id
                        WHERE approver.id=NEW.approved_by_id
                          AND approver.school_id=NEW.school_id
                          AND profile.access_category=approver.access_category
                          AND permission.code='accounts.manage'
                        UNION
                        SELECT permission.code
                        FROM accounts_userresponsibility responsibility
                        JOIN accounts_permissionprofile profile
                          ON profile.id=responsibility.profile_id
                        JOIN accounts_permissionprofile_permission_catalog assignment
                          ON assignment.permissionprofile_id=profile.id
                        JOIN accounts_permission permission
                          ON permission.code=assignment.permission_id
                        WHERE responsibility.user_id=NEW.approved_by_id
                          AND responsibility.school_id=NEW.school_id
                          AND responsibility.valid_from <= CURRENT_DATE
                          AND (responsibility.valid_until IS NULL OR responsibility.valid_until >= CURRENT_DATE)
                          AND (responsibility.scope_type='school'
                               OR (responsibility.scope_type=NEW.scope_type
                                   AND responsibility.scope_id=NEW.scope_id))
                          AND permission.code='accounts.manage'
                        UNION
                        SELECT permission.code
                        FROM accounts_individualpermission override
                        JOIN accounts_permission permission
                          ON permission.code=override.permission_id
                        WHERE override.user_id=NEW.approved_by_id
                          AND override.school_id=NEW.school_id
                          AND override.effect='grant'
                          AND (override.scope_type='school'
                               OR (override.scope_type=NEW.scope_type
                                   AND override.scope_id=NEW.scope_id))
                          AND permission.code='accounts.manage'
                    )
                    SELECT 1 FROM authority
               ) THEN
                RAISE EXCEPTION 'approver lacks effective accounts.manage authority'
                    USING ERRCODE='23514';
            END IF;
            IF NEW.approved_by_id IS NOT NULL
               AND NEW.approval_status='approved'
               AND EXISTS (
                    SELECT 1
                    FROM accounts_individualpermission override
                    WHERE override.user_id=NEW.approved_by_id
                      AND override.school_id=NEW.school_id
                      AND override.permission_id='accounts.manage'
                      AND override.effect='deny'
                      AND (override.scope_type='school'
                           OR (override.scope_type=NEW.scope_type
                               AND override.scope_id=NEW.scope_id))
               ) THEN
                RAISE EXCEPTION 'explicit deny prevents delegation approval'
                    USING ERRCODE='23514';
            END IF;
            IF NEW.valid_from >= NEW.expires_at THEN
                RAISE EXCEPTION 'delegation expiry must follow valid_from'
                    USING ERRCODE='23514';
            END IF;
            IF NEW.revoked_at IS NOT NULL AND NEW.revoked_at < NEW.valid_from THEN
                RAISE EXCEPTION 'delegation cannot be revoked before valid_from'
                    USING ERRCODE='23514';
            END IF;
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;
        """
    )
    cursor.execute(
        "DROP TRIGGER IF EXISTS trg_delegation_integrity ON accounts_permissiondelegation"
    )
    cursor.execute(
        """
        CREATE TRIGGER trg_delegation_integrity
        BEFORE INSERT OR UPDATE ON accounts_permissiondelegation
        FOR EACH ROW EXECUTE FUNCTION enforce_delegation_integrity()
        """
    )


def remove_authority_check(apps, schema_editor):
    if schema_editor.connection.vendor != "postgresql":
        return
    cursor = schema_editor.connection.cursor()
    cursor.execute(
        "DROP TRIGGER IF EXISTS trg_delegation_integrity ON accounts_permissiondelegation"
    )
    cursor.execute("DROP FUNCTION IF EXISTS enforce_delegation_integrity()")


class Migration(migrations.Migration):
    dependencies = [("accounts", "0008_database_scope_delegation_constraints")]

    operations = [migrations.RunPython(add_authority_check, remove_authority_check)]
