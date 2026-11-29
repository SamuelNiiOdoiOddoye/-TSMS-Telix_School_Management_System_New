# Legacy JSON migration preparation

The Django `schoolops` app runs alongside the legacy Tkinter application. Use the
preparation command to inventory the legacy JSON collections and review their
proposed mapping before designing any production migration:

```powershell
cd backend
python manage.py prepare_legacy_migration
```

By default, the command reads only the known legacy JSON collection filenames
from the repository root and writes `migration-preparation-report.json` and an
append-only `migration-preparation.log` under
`~/.telix/migration-preparation`. Override paths when preparing a synthetic
fixture or a separately supplied source copy:

```powershell
python manage.py prepare_legacy_migration `
  --source-dir tests/fixtures/legacy_migration `
  --output-dir $HOME/migration-review
```

The command is permanently dry-run only: it does not connect to, inspect, or
write to Django's database, and it has no import/apply option. Its report records
source filenames, field names and counts, validation totals, duplicate counts,
relationship resolution counts, candidate field mappings, and items requiring
manual review. It does not copy record values into the report or log. Treat the
source files themselves as sensitive and run against an authorized copy.

The checked-in `backend/tests/fixtures/legacy_migration` data is synthetic and
includes deliberate duplicate, unresolved-reference, and invalid-attendance
cases to exercise the report. It is not a production seed and must never be
imported. A missing target model
or an unresolved/manual mapping is a planning item, not permission to discard
or transform data automatically. Review the report and reconcile data with the
business owner before any future import project is separately approved and
implemented.

The command is repeatable: each run replaces the JSON report and appends one
summary-only line to the log. It never changes legacy JSON, database records, or
the synthetic fixture files.
