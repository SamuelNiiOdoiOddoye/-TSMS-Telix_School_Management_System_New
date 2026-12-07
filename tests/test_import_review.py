from uuid import uuid4

from telix.platform.audit import AuditLog
from telix.platform.import_review import ImportCandidate, ImportReviewService, ImportStatus
from telix.platform.staging import JsonStagingService
from telix.platform.tenancy import TenantContext


def test_import_review_detects_duplicates_and_promotes_only_approved(tmp_path):
    tenant = TenantContext.create(uuid4(), "school")
    batch = JsonStagingService(tmp_path / "staging").stage(
        tenant, "students", [{"student_id": "STU-1"}, {"student_id": "STU-2"}]
    )
    audit = AuditLog(tmp_path / "audit.json", tenant)
    service = ImportReviewService(audit)
    candidates = service.preview(batch, ["STU-1"], "student_id")
    assert candidates[0].status == ImportStatus.CONFLICT
    approved = [
        ImportCandidate(c.index, c.record, ImportStatus.APPROVED)
        for c in candidates
        if c.status == ImportStatus.PENDING
    ]
    stored = []
    assert service.promote(batch, approved, stored.append, "admin") == 1
    assert stored == [{"student_id": "STU-2"}]
    assert audit.verify()
