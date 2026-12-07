"""Email/password authentication constrained to an explicitly selected school."""

from __future__ import annotations

from django.contrib.auth.backends import BaseBackend
from django.contrib.auth.hashers import make_password

from accounts.models import User, UserManager


class SchoolAuthenticationBackend(BaseBackend):
    def authenticate(
        self,
        request,
        username: str | None = None,
        password: str | None = None,
        school_id=None,
        **kwargs,
    ) -> User | None:
        email = username or kwargs.get("email")
        if not email or not password or not school_id:
            return None
        try:
            user = User.objects.get(
                email=UserManager.normalize_email_address(email),
                school_id=school_id,
            )
        except User.DoesNotExist:
            # Keep the password-hash work for unknown users to reduce timing signals.
            make_password(password)
            return None
        if user.check_password(password) and user.is_active:
            return user
        return None

    def get_user(self, user_id) -> User | None:
        try:
            return User.objects.get(pk=user_id, is_active=True)
        except User.DoesNotExist:
            return None
