## [milestone-1] Tenant-safe web foundation close-out
- Codebase/domain discoveries: PostgreSQL RLS policy failures surface through Django as a database error with PostgreSQL SQLSTATE `42501` (insufficient privilege), not necessarily `IntegrityError`. A temporary local PostgreSQL cluster made it possible to prove the RLS contract without changing the existing service or treating SQLite skips as evidence.
- Wrong assumptions and corrections: Docker was absent, but PostgreSQL 18 binaries and a running service were installed. The service account password was unavailable; an isolated, loopback-only temporary cluster was initialized instead and deleted after verification.
- Debugging dead-ends and what actually worked: the RLS test's `IntegrityError` expectation failed against a real server; asserting `DatabaseError` plus SQLSTATE `42501` verified both the insert and tenant-move policy denials.
- Remediation update: live PostgreSQL 18 runtime-role tests passed with
  `telix_app`; 3 tests passed, and `verify_rls` passed using the runtime role.
- Techniques/patterns worth reusing: run RLS tests as an isolated non-superuser `NOBYPASSRLS` role with `CREATEDB`; bind the test cluster to loopback and remove it after the test. Keep SQLite tests scoped to API/model behavior only.
- Learnings consumed: []
