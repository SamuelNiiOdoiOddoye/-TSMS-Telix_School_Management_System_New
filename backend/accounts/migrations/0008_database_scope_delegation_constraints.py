from django.db import migrations, models


def add_constraints(apps, schema_editor):
    if schema_editor.connection.vendor != "postgresql":
        return
    cursor = schema_editor.connection.cursor()
    cursor.execute(
        """
        CREATE OR REPLACE FUNCTION enforce_individual_permission_scope()
        RETURNS trigger AS $$
        BEGIN
            IF NEW.scope_type NOT IN ('school','branch','department','class','subject','other') THEN
                RAISE EXCEPTION 'invalid individual permission scope'
                    USING ERRCODE = '23514';
            END IF;
            IF NEW.scope_type = 'school' AND NEW.scope_id IS NOT NULL THEN
                RAISE EXCEPTION 'school-wide scope cannot have scope_id'
                    USING ERRCODE = '23514';
            END IF;
            IF NEW.scope_type <> 'school' AND NEW.scope_id IS NULL THEN
                RAISE EXCEPTION 'scoped permission requires scope_id'
                    USING ERRCODE = '23514';
            END IF;
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;
        """
    )
    cursor.execute(
        "DROP TRIGGER IF EXISTS trg_individual_permission_scope ON accounts_individualpermission"
    )
    cursor.execute(
        """
        CREATE TRIGGER trg_individual_permission_scope
        BEFORE INSERT OR UPDATE ON accounts_individualpermission
        FOR EACH ROW EXECUTE FUNCTION enforce_individual_permission_scope()
        """
    )

    cursor.execute(
        """
        CREATE OR REPLACE FUNCTION enforce_delegation_integrity()
        RETURNS trigger AS $$
        BEGIN
            IF NEW.scope_type NOT IN ('school','branch','department','class','subject','other') THEN
                RAISE EXCEPTION 'invalid delegation scope'
                    USING ERRCODE = '23514';
            END IF;
            IF NEW.scope_type = 'school' AND NEW.scope_id IS NOT NULL THEN
                RAISE EXCEPTION 'school-wide delegation cannot have scope_id'
                    USING ERRCODE = '23514';
            END IF;
            IF NEW.scope_type <> 'school' AND NEW.scope_id IS NULL THEN
                RAISE EXCEPTION 'scoped delegation requires scope_id'
                    USING ERRCODE = '23514';
            END IF;
            IF NEW.approved_by_id IS NOT NULL THEN
                IF NEW.approved_by_id = NEW.delegator_id THEN
                    RAISE EXCEPTION 'delegator cannot approve own delegation'
                        USING ERRCODE = '23514';
                END IF;
                IF NEW.approved_by_id = NEW.delegate_id THEN
                    RAISE EXCEPTION 'delegate cannot approve own delegation'
                        USING ERRCODE = '23514';
                END IF;
            END IF;
            IF NEW.approved_by_id IS NOT NULL THEN
                IF NOT EXISTS (
                    SELECT 1
                    FROM accounts_user approver
                    WHERE approver.id = NEW.approved_by_id
                      AND approver.school_id = NEW.school_id
                      AND approver.is_active
                ) THEN
                    RAISE EXCEPTION 'approver is inactive or belongs to another school'
                        USING ERRCODE = '23514';
                END IF;
            END IF;
            IF NEW.approval_status = 'approved'
               AND (NEW.approved_by_id IS NULL OR NEW.approved_at IS NULL) THEN
                RAISE EXCEPTION 'approved delegation requires approver and approval time'
                    USING ERRCODE = '23514';
            END IF;
            IF NEW.approved_by_id IS NOT NULL
               AND NEW.approved_at IS NULL
               AND NEW.approval_status <> 'pending' THEN
                RAISE EXCEPTION 'delegation approval requires approval time'
                    USING ERRCODE = '23514';
            END IF;
            IF NEW.valid_from >= NEW.expires_at THEN
                RAISE EXCEPTION 'delegation expiry must follow valid_from'
                    USING ERRCODE = '23514';
            END IF;
            IF NEW.revoked_at IS NOT NULL
               AND NEW.revoked_at < NEW.valid_from THEN
                RAISE EXCEPTION 'delegation cannot be revoked before valid_from'
                    USING ERRCODE = '23514';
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


def remove_constraints(apps, schema_editor):
    if schema_editor.connection.vendor != "postgresql":
        return
    cursor = schema_editor.connection.cursor()
    cursor.execute(
        "DROP TRIGGER IF EXISTS trg_individual_permission_scope ON accounts_individualpermission"
    )
    cursor.execute(
        "DROP TRIGGER IF EXISTS trg_delegation_integrity ON accounts_permissiondelegation"
    )
    cursor.execute("DROP FUNCTION IF EXISTS enforce_individual_permission_scope()")
    cursor.execute("DROP FUNCTION IF EXISTS enforce_delegation_integrity()")


class Migration(migrations.Migration):
    dependencies = [("accounts", "0007_live_authority_constraints")]

    operations = [
        migrations.AddConstraint(
            model_name="individualpermission",
            constraint=models.CheckConstraint(
                condition=(
                    models.Q(scope_type="school", scope_id__isnull=True)
                    | (
                        ~models.Q(scope_type="school")
                        & models.Q(
                            scope_type__in=["branch", "department", "class", "subject", "other"],
                            scope_id__isnull=False,
                        )
                    )
                ),
                name="chk_individual_permission_scope",
            ),
        ),
        migrations.AddConstraint(
            model_name="permissiondelegation",
            constraint=models.CheckConstraint(
                condition=(
                    models.Q(scope_type="school", scope_id__isnull=True)
                    | (
                        ~models.Q(scope_type="school")
                        & models.Q(
                            scope_type__in=["branch", "department", "class", "subject", "other"],
                            scope_id__isnull=False,
                        )
                    )
                ),
                name="chk_permission_delegation_scope",
            ),
        ),
        migrations.RunPython(add_constraints, remove_constraints),
    ]
