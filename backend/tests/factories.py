"""Small explicit test fixtures for school-scoped identities."""

import uuid

from accounts.models import ACCESS_ADMIN, Permission, PermissionProfile, User
from tenancy.context import set_current_tenant
from tenancy.models import School


def create_school(*, name: str = "North School", slug: str | None = None) -> School:
    school_id = uuid.uuid4()
    set_current_tenant(school_id)
    return School.objects.create(
        id=school_id,
        name=name,
        slug=slug or f"school-{school_id.hex[:10]}",
    )


def create_profile(
    school: School,
    *,
    name: str = "Administrator",
    category: str = ACCESS_ADMIN,
    permissions: list[str] | None = None,
) -> PermissionProfile:
    set_current_tenant(school.pk)
    profile = PermissionProfile.objects.create(
        school=school,
        name=name,
        access_category=category,
    )
    assigned_permissions = (
        permissions if permissions is not None else ["accounts.manage", "school.view"]
    )
    Permission.objects.bulk_create(
        [Permission(code=code, label=code) for code in assigned_permissions],
        ignore_conflicts=True,
    )
    profile.permission_catalog.set(Permission.objects.filter(code__in=assigned_permissions))
    return profile


def create_user(
    school: School,
    profile: PermissionProfile,
    *,
    email: str = "admin@example.test",
    password: str = "School-safe-Password-908!",
    category: str = ACCESS_ADMIN,
    official_position: str = "headteacher_principal",
) -> User:
    set_current_tenant(school.pk)
    return User.objects.create_user(
        email,
        password,
        school=school,
        access_category=category,
        official_position=official_position,
        permission_profile=profile,
    )
