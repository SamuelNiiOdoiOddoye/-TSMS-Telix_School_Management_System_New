"""School permission codes used by API boundaries, not position labels."""

from rest_framework.permissions import BasePermission

ACCOUNT_MANAGE = "accounts.manage"
SCHOOL_VIEW = "school.view"


def effective_permissions(user, *, scope_type: str = "school", scope_id=None, now=None):
    """Resolve profile, individual and active-delegation permissions; denies win."""
    from django.utils import timezone

    if not user or not getattr(user, "is_authenticated", False):
        return frozenset()

    profile = getattr(user, "permission_profile", None)
    allowed = (
        set(profile.permissions or []) if profile and profile.school_id == user.school_id else set()
    )
    if profile:
        allowed.update(profile.permission_catalog.values_list("code", flat=True))

    for override in user.permission_overrides.select_related("permission").all():
        if override.scope_type != scope_type:
            continue
        if scope_type != "school" and str(override.scope_id) != str(scope_id):
            continue
        if override.effect == "deny":
            allowed.discard(override.permission_id)
        elif override.effect == "grant":
            allowed.add(override.permission_id)

    current = now or timezone.now()
    for delegation in user.delegations_received.select_related("permission").filter(
        school_id=user.school_id,
        valid_from__lte=current,
        expires_at__gt=current,
        revoked_at__isnull=True,
    ):
        if delegation.scope_type != scope_type:
            continue
        if scope_type != "school" and str(delegation.scope_id) != str(scope_id):
            continue
        allowed.add(delegation.permission_id)

    return frozenset(code for code in allowed if isinstance(code, str) and code)


class HasSchoolPermission(BasePermission):
    """Require an explicit permission in the user's school-scoped profile."""

    required_permission: str | None = None

    def has_permission(self, request, view) -> bool:
        user = request.user
        required = getattr(view, "required_permission", self.required_permission)
        if not user or not user.is_authenticated or not required:
            return False
        scope_type = getattr(view, "required_scope_type", "school")
        scope_id = getattr(view, "required_scope_id", None)
        return required in effective_permissions(
            user,
            scope_type=scope_type,
            scope_id=scope_id,
        )
