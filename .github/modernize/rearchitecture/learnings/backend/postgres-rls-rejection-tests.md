# PostgreSQL RLS rejection tests

PostgreSQL row-security policy violations map to Django database errors with SQLSTATE `42501`, so tests should assert the SQLSTATE rather than assume a constraint-style `IntegrityError`.

## What Happened

During the Telix School Management System Milestone 1 close-out, the live
PostgreSQL test for cross-school inserts failed because it expected
`IntegrityError`. PostgreSQL raised `InsufficientPrivilege` for the
`WITH CHECK` policy, which Django exposed as a `DatabaseError` subclass. The
same classification applies to a rejected tenant reassignment.

## Takeaway

Catch `django.db.DatabaseError` around each RLS-rejected operation and assert
that its underlying driver error has SQLSTATE `42501`. Run these tests against
PostgreSQL and a role without superuser or `BYPASSRLS`; SQLite cannot validate
this behavior.

## Example

```python
with self.assertRaises(DatabaseError) as error:
    with transaction.atomic():
        perform_cross_tenant_write()
assert error.exception.__cause__.sqlstate == "42501"
```

## History

- 2026-11-28 (Telix School Management System/milestone-1): initial
- 2026-11-28 (remediation): live tests also run against `telix_app`, not only
  the migration role. `telix_migrator` owns the schema and applies migrations;
  `telix_app` executes the runtime assertions and must be non-owner,
  NOBYPASSRLS and non-superuser.
