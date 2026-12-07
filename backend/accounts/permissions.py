"""School permission codes used by API boundaries, not position labels."""

from rest_framework.permissions import BasePermission
from django.db.models import Q

ACCOUNT_MANAGE = "accounts.manage"
SCHOOL_VIEW = "school.view"
RECORDS_MANAGE = "records.manage"


def effective_permissions(
    user,
    *,
    scope_type: str = "school",
    scope_id=None,
    now=None,
    allow_delegations: bool = True,
):
    """Resolve profile, individual and active-delegation permissions; denies win."""
    from datetime import date

    from django.utils import timezone

    if not user or not getattr(user, "is_authenticated", False):
        return frozenset()

    allowed = set()
    profile = getattr(user, "permission_profile", None)
    if (
        profile
        and profile.school_id == user.school_id
        and profile.access_category == user.access_category
    ):
        allowed.update(profile.permission_catalog.values_list("code", flat=True))

    current = now or timezone.now()
    current_date = current.date() if hasattr(current, "date") else date.today()
    responsibilities = (
        user.responsibilities.select_related("profile")
        .filter(
            school_id=user.school_id,
            valid_from__lte=current_date,
        )
        .filter(Q(valid_until__isnull=True) | Q(valid_until__gte=current_date))
    )
    for responsibility in responsibilities:
        assigned_profile = responsibility.profile
        if (
            not assigned_profile
            or assigned_profile.school_id != user.school_id
            or assigned_profile.access_category != user.access_category
            or not _scope_applies(
                responsibility.scope_type,
                responsibility.scope_id,
                scope_type,
                scope_id,
            )
        ):
            continue
        allowed.update(assigned_profile.permission_catalog.values_list("code", flat=True))

    denied = set()
    for override in user.permission_overrides.select_related("permission").all():
        if not _scope_applies(override.scope_type, override.scope_id, scope_type, scope_id):
            continue
        if override.effect == "deny":
            denied.add(override.permission_id)
        elif override.effect == "grant":
            allowed.add(override.permission_id)

    if allow_delegations:
        for delegation in user.delegations_received.select_related(
            "permission", "delegator"
        ).filter(
            school_id=user.school_id,
            approval_status="approved",
            valid_from__lte=current,
            expires_at__gt=current,
            revoked_at__isnull=True,
        ):
            if not getattr(delegation.permission, "is_delegable", True):
                continue
            delegator = delegation.delegator
            if (
                not delegator
                or not delegator.is_active
                or not user.is_active
                or delegator.school_id != user.school_id
                or not _scope_applies(
                    delegation.scope_type,
                    delegation.scope_id,
                    scope_type,
                    scope_id,
                )
            ):
                continue
            delegator_permissions = effective_permissions(
                delegator,
                scope_type=delegation.scope_type,
                scope_id=delegation.scope_id,
                now=current,
                allow_delegations=False,
            )
            if delegation.permission_id not in delegator_permissions:
                continue
            allowed.add(delegation.permission_id)

    allowed.difference_update(denied)
    return frozenset(code for code in allowed if isinstance(code, str) and code)


def _scope_applies(assigned_type: str, assigned_id, requested_type: str, requested_id) -> bool:
    if assigned_type == "school":
        return True
    return assigned_type == requested_type and str(assigned_id) == str(requested_id)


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
