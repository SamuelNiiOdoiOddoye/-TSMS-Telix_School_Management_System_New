# Technology Stack

## Current implementation

- **Language:** Python; `.python-version` records the repository development baseline.
- **Minimum runtime:** Python 3.10 or later, as declared in `pyproject.toml`.
- **Desktop UI:** Tkinter and ttk.
- **Persistence:** local JSON files through repository/storage abstractions, with per-file pre-write backups and temporary-file replacement.
- **Authentication:** local account records, salted scrypt password hashing, in-memory sessions, and fixed V1 roles.
- **Money:** `Decimal` for parsing, validation, and aggregation; decimal values are serialized as strings in JSON.
- **Testing and quality:** unittest-based tests, Ruff, mypy, and GitHub Actions CI as configured in the repository.

## Not implemented in the current runtime

There is no Django web server, Django REST Framework API, ORM, PostgreSQL database, Redis/Celery worker, Next.js/React frontend, Flutter client, tenant middleware, school VPN configuration, or device authorization service in this codebase.

## Target direction

Django/PostgreSQL and multi-tenancy are target design considerations for the future platform, not current dependencies. The broader target also includes a school-local deployment, per-school data isolation, VPN/network configuration, bounded offline device authorization, device lifecycle management, encrypted backups, and controlled recovery.

The V2 product direction may include web/mobile interfaces and additional integrations, but specific technologies and service boundaries require architecture approval. Do not represent candidate technologies as selected implementation dependencies unless the repository and approved architecture are updated accordingly.

## Recommended target stack — proposed, pending approval

The current recommendation for the future school-local platform is:

- Python + Django for the backend application.
- Django REST Framework for the API boundary.
- PostgreSQL as the authoritative database on the school-local server.
- React + TypeScript for the web client, with Tailwind CSS for styling.
- Docker Compose for repeatable deployment, subject to deployment testing.
- Redis + Celery only when defined background-processing needs justify the operational cost.
- Django tests, pytest where useful, API integration tests, and explicit authorization/tenant-isolation tests.

This recommendation does not change the current runtime. The existing Tkinter/JSON desktop application remains the current implementation and is not intended to become the final networked multi-device client. The school-local PostgreSQL server is authoritative. Disconnected clients require a separately specified bounded local cache/queue and synchronization protocol; they must not independently operate as authorities using a copied full database.

**Decision status:** recommended, not yet explicitly approved as the final stack. Docker deployment details, Redis/Celery adoption, operating system, VPN technology, and mobile technology remain subject to engineering review.

## Migration implications

The current desktop UI and JSON persistence are not a production-ready multi-tenant server. Existing domain validators, normalizers, and service behaviour may inform the rebuild, but migration requires explicit schema mapping, data validation, duplicate/conflict handling, financial reconciliation, rollback, and school acceptance.