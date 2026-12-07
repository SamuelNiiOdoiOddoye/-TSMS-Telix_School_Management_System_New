from uuid import uuid4

import pytest

from telix.platform import JsonStagingService, StagingError, TenantContext, TenantContextError


def test_staging_round_trip_is_tenant_scoped(tmp_path):
    tenant = TenantContext.create(uuid4(), "Example-School")
    service = JsonStagingService(tmp_path)
    batch = service.stage(tenant, "students", [{"student_id": "STU-1", "name": "Ama"}])

    assert service.load(tenant, batch.batch_id).records == batch.records
    with pytest.raises(StagingError):
        service.load(TenantContext.create(uuid4(), tenant.school_slug), batch.batch_id)


def test_tenant_context_normalizes_slug_and_rejects_invalid_values():
    tenant = TenantContext.create(uuid4(), "  My-School ")
    assert tenant.school_slug == "my-school"
    with pytest.raises(TenantContextError):
        TenantContext.create("not-a-uuid", "school")
    with pytest.raises(TenantContextError):
        TenantContext.create(uuid4(), "school name")
