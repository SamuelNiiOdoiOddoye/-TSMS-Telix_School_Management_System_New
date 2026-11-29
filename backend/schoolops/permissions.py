from rest_framework.permissions import SAFE_METHODS, BasePermission

from accounts.permissions import effective_permissions


class HasDomainPermission(BasePermission):
    """Require an explicit, tenant-scoped view/manage grant for each domain."""

    def has_permission(self, request, view) -> bool:
        user = request.user
        domain = getattr(view, "permission_domain", None)
        if not domain or not user or not user.is_authenticated:
            return False
        verb = "view" if request.method in SAFE_METHODS else "manage"
        required = f"{domain}.{verb}"
        return required in effective_permissions(user)
