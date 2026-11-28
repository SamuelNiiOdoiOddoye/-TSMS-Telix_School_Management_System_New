"""Tenant-owned user identities and configurable school permission profiles."""

from __future__ import annotations

import uuid
from typing import Any

from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.core.exceptions import ValidationError
from django.db import models

ACCESS_ADMIN = "school_administrator"
ACCESS_STAFF = "school_staff"
ACCESS_CATEGORIES = ((ACCESS_ADMIN, "School Administrator"), (ACCESS_STAFF, "School Staff"))
ADMIN_POSITIONS = {
    "headteacher_principal",
    "deputy_headteacher",
    "head_of_academics",
    "head_of_administration",
    "head_of_school_operations",
    "other",
}
STAFF_POSITIONS = {
    "teacher",
    "subject_teacher",
    "class_teacher",
    "finance_officer",
    "accounts_assistant",
    "school_nurse",
    "librarian",
    "ict_officer",
    "records_officer",
    "guidance_counsellor",
    "laboratory_technician",
    "administrative_assistant",
    "other",
}


class PermissionProfile(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    school = models.ForeignKey("tenancy.School", on_delete=models.CASCADE, related_name="profiles")
    name = models.CharField(max_length=100)
    access_category = models.CharField(max_length=32, choices=ACCESS_CATEGORIES)
    permissions = models.JSONField(default=list)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(fields=["school", "name"], name="uniq_profile_name_per_school")
        ]

    def clean(self) -> None:
        super().clean()
        if not isinstance(self.permissions, list) or not all(
            isinstance(code, str) and code for code in self.permissions
        ):
            raise ValidationError({"permissions": "Permissions must be a list of non-empty codes."})

    def __str__(self) -> str:
        return f"{self.name} ({self.school_id})"


class UserManager(BaseUserManager["User"]):
    use_in_migrations = True

    @staticmethod
    def normalize_email_address(email: str) -> str:
        return email.strip().casefold()

    def create_user(
        self,
        email: str,
        password: str | None,
        *,
        school,
        access_category: str,
        official_position: str,
        custom_position: str = "",
        permission_profile: PermissionProfile | None = None,
        **extra_fields: Any,
    ) -> "User":
        if not email:
            raise ValueError("An email address is required.")
        if school is None:
            raise ValueError("A school is required.")
        user = self.model(
            email=self.normalize_email_address(email),
            school=school,
            access_category=access_category,
            official_position=official_position,
            custom_position=custom_position.strip(),
            permission_profile=permission_profile,
            **extra_fields,
        )
        user.set_password(password)
        user.full_clean(exclude=["last_login"])
        user.save(using=self._db)
        return user


class User(AbstractBaseUser):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    school = models.ForeignKey("tenancy.School", on_delete=models.PROTECT, related_name="users")
    email = models.EmailField(max_length=254)
    first_name = models.CharField(max_length=100, blank=True)
    last_name = models.CharField(max_length=100, blank=True)
    access_category = models.CharField(max_length=32, choices=ACCESS_CATEGORIES)
    official_position = models.CharField(max_length=80)
    custom_position = models.CharField(max_length=120, blank=True)
    permission_profile = models.ForeignKey(
        PermissionProfile,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="users",
    )
    is_active = models.BooleanField(default=True)
    date_joined = models.DateTimeField(auto_now_add=True)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["school", "access_category", "official_position"]

    class Meta:
        ordering = ["email"]
        constraints = [
            models.UniqueConstraint(fields=["school", "email"], name="uniq_user_email_per_school")
        ]

    def clean(self) -> None:
        super().clean()
        self.email = UserManager.normalize_email_address(self.email)
        allowed_positions = (
            ADMIN_POSITIONS if self.access_category == ACCESS_ADMIN else STAFF_POSITIONS
        )
        if self.official_position not in allowed_positions:
            raise ValidationError(
                {"official_position": "Choose a position for this access category."}
            )
        if self.official_position == "other" and not self.custom_position.strip():
            raise ValidationError({"custom_position": "Enter the custom official position."})
        if self.official_position != "other" and self.custom_position.strip():
            raise ValidationError(
                {"custom_position": "Only provide a custom position when position is Other."}
            )
        if self.permission_profile_id and self.school_id:
            if self.permission_profile.school_id != self.school_id:
                raise ValidationError({"permission_profile": "Profile must belong to this school."})
            if self.permission_profile.access_category != self.access_category:
                raise ValidationError(
                    {"permission_profile": "Profile category must match the user's category."}
                )

    def get_username(self) -> str:
        return self.email

    def get_full_name(self) -> str:
        return f"{self.first_name} {self.last_name}".strip() or self.email

    def __str__(self) -> str:
        return self.email
