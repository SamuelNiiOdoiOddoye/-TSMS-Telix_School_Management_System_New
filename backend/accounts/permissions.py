"""School permission codes used by API boundaries, not position labels."""

from rest_framework.permissions import BasePermission

ACCOUNT_MANAGE = "accounts.manage"
SCHOOL_VIEW = "school.view"


class HasSchoolPermission(BasePermission):
    """Require an explicit permission in the user's school-scoped profile."""

    required_permission: str | None = None

    def has_permission(self, request, view) -> bool:
        user = request.user
        required = getattr(view, "required_permission", self.required_permission)
        if not user or not user.is_authenticated or not required:
            return False
        profile = getattr(user, "permission_profile", None)
        return bool(
            profile
            and profile.school_id == user.school_id
            and profile.access_category == user.access_category
            and required in profile.permissions
        )
