"""Tenant-owned user identities and configurable school permission profiles."""

from __future__ import annotations

import uuid
from typing import Any

from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.password_validation import validate_password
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


SCOPE_SCHOOL = "school"
SCOPE_BRANCH = "branch"
SCOPE_DEPARTMENT = "department"
SCOPE_CLASS = "class"
SCOPE_SUBJECT = "subject"
SCOPE_OTHER = "other"
PERMISSION_SCOPES = (
    (SCOPE_SCHOOL, "Entire school"),
    (SCOPE_BRANCH, "Branch"),
    (SCOPE_DEPARTMENT, "Department"),
    (SCOPE_CLASS, "Class"),
    (SCOPE_SUBJECT, "Subject"),
    (SCOPE_OTHER, "Other organizational unit"),
)


class Permission(models.Model):
    """Stable permission-catalogue entry used by profiles and assignments."""

    code = models.CharField(max_length=100, primary_key=True)
    label = models.CharField(max_length=180)
    description = models.TextField(blank=True)
    is_delegable = models.BooleanField(default=True)

    def __str__(self) -> str:
        return self.code


class PermissionProfile(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    school = models.ForeignKey("tenancy.School", on_delete=models.CASCADE, related_name="profiles")
    name = models.CharField(max_length=100)
    access_category = models.CharField(max_length=32, choices=ACCESS_CATEGORIES)
    permission_catalog = models.ManyToManyField(
        Permission,
        blank=True,
        related_name="profiles",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(fields=["school", "name"], name="uniq_profile_name_per_school")
        ]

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
        if not password:
            raise ValueError("A password is required.")
        user = self.model(
            email=self.normalize_email_address(email),
            school=school,
            access_category=access_category,
            official_position=official_position,
            custom_position=custom_position.strip(),
            permission_profile=permission_profile,
            **extra_fields,
        )
        validate_password(password, user)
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

    def set_validated_password(self, password: str) -> None:
        """Apply Django's configured validators before hashing a password."""
        if not password:
            raise ValidationError({"password": "A password is required."})
        validate_password(password, self)
        self.set_password(password)

    def __str__(self) -> str:
        return self.email


class IndividualPermission(models.Model):
    """Explicit per-user grants or explicit deny overrides."""

    GRANT = "grant"
    DENY = "deny"
    EFFECT_CHOICES = ((GRANT, "Grant"), (DENY, "Deny"))

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    school = models.ForeignKey(
        "tenancy.School", on_delete=models.CASCADE, related_name="permission_overrides"
    )
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="permission_overrides")
    permission = models.ForeignKey(Permission, on_delete=models.PROTECT)
    effect = models.CharField(max_length=8, choices=EFFECT_CHOICES)
    scope_type = models.CharField(max_length=16, choices=PERMISSION_SCOPES, default=SCOPE_SCHOOL)
    scope_id = models.UUIDField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["school", "user", "permission", "scope_type", "scope_id"],
                name="uniq_permission_override",
                nulls_distinct=False,
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(scope_type="school", scope_id__isnull=True)
                    | (
                        ~models.Q(scope_type="school")
                        & models.Q(
                            scope_type__in=[
                                "branch",
                                "department",
                                "class",
                                "subject",
                                "other",
                            ],
                            scope_id__isnull=False,
                        )
                    )
                ),
                name="chk_individual_permission_scope",
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if self.school_id != self.user.school_id:
            raise ValidationError({"school": "Override must belong to the user's school."})
        if self.scope_type != SCOPE_SCHOOL and self.scope_id is None:
            raise ValidationError({"scope_id": "A scoped permission requires a scope identifier."})
        if self.scope_type == SCOPE_SCHOOL and self.scope_id is not None:
            raise ValidationError(
                {"scope_id": "School-wide permissions must not specify a scope identifier."}
            )


class UserResponsibility(models.Model):
    """Multiple official responsibilities without making position a privilege source."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    school = models.ForeignKey(
        "tenancy.School", on_delete=models.CASCADE, related_name="responsibilities"
    )
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="responsibilities")
    position = models.CharField(max_length=80)
    custom_position = models.CharField(max_length=120, blank=True)
    scope_type = models.CharField(max_length=16, choices=PERMISSION_SCOPES, default=SCOPE_SCHOOL)
    scope_id = models.UUIDField(null=True, blank=True)
    profile = models.ForeignKey(
        PermissionProfile,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="responsibilities",
    )
    valid_from = models.DateField()
    valid_until = models.DateField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["school", "user", "position", "scope_type", "scope_id"],
                name="uniq_user_responsibility",
                nulls_distinct=False,
            ),
            models.CheckConstraint(
                condition=models.Q(valid_until__isnull=True)
                | models.Q(valid_until__gte=models.F("valid_from")),
                name="chk_responsibility_valid_range",
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if self.school_id != self.user.school_id:
            raise ValidationError({"school": "Responsibility must belong to the user's school."})
        if self.profile_id:
            if self.profile.school_id != self.school_id:
                raise ValidationError(
                    {"profile": "Responsibility profile must belong to this school."}
                )
            if self.profile.access_category != self.user.access_category:
                raise ValidationError(
                    {"profile": "Responsibility profile category must match the user's category."}
                )
        if self.scope_type != SCOPE_SCHOOL and self.scope_id is None:
            raise ValidationError(
                {"scope_id": "A scoped responsibility requires a scope identifier."}
            )
        if self.valid_until and self.valid_until < self.valid_from:
            raise ValidationError({"valid_until": "Responsibility end must not precede its start."})


class PermissionDelegation(models.Model):
    """Foundation for temporary, revocable permission delegation."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    school = models.ForeignKey(
        "tenancy.School", on_delete=models.CASCADE, related_name="delegations"
    )
    delegator = models.ForeignKey(User, on_delete=models.CASCADE, related_name="delegations_given")
    delegate = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="delegations_received"
    )
    permission = models.ForeignKey(Permission, on_delete=models.PROTECT)
    scope_type = models.CharField(max_length=16, choices=PERMISSION_SCOPES, default=SCOPE_SCHOOL)
    scope_id = models.UUIDField(null=True, blank=True)
    valid_from = models.DateTimeField()
    expires_at = models.DateTimeField()
    revoked_at = models.DateTimeField(null=True, blank=True)
    APPROVAL_PENDING = "pending"
    APPROVAL_APPROVED = "approved"
    APPROVAL_REJECTED = "rejected"
    APPROVAL_CHOICES = (
        (APPROVAL_PENDING, "Pending"),
        (APPROVAL_APPROVED, "Approved"),
        (APPROVAL_REJECTED, "Rejected"),
    )
    approval_status = models.CharField(
        max_length=12, choices=APPROVAL_CHOICES, default=APPROVAL_PENDING
    )
    approved_by = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="delegations_approved",
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(expires_at__gt=models.F("valid_from")),
                name="chk_delegation_expiry_after_start",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(
                        approval_status="pending",
                        approved_by__isnull=True,
                        approved_at__isnull=True,
                    )
                    | models.Q(
                        approval_status__in=["approved", "rejected"],
                        approved_by__isnull=False,
                        approved_at__isnull=False,
                    )
                ),
                name="chk_delegation_approval_state",
            ),
            models.CheckConstraint(
                condition=~models.Q(delegator=models.F("delegate")),
                name="chk_delegation_distinct_users",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(scope_type="school", scope_id__isnull=True)
                    | (
                        ~models.Q(scope_type="school")
                        & models.Q(
                            scope_type__in=[
                                "branch",
                                "department",
                                "class",
                                "subject",
                                "other",
                            ],
                            scope_id__isnull=False,
                        )
                    )
                ),
                name="chk_permission_delegation_scope",
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if self.delegator.school_id != self.school_id or self.delegate.school_id != self.school_id:
            raise ValidationError({"school": "Delegation users must belong to the same school."})
        if not self.delegator.is_active or not self.delegate.is_active:
            raise ValidationError({"delegator": "Both delegation accounts must be active."})
        if self.scope_type != SCOPE_SCHOOL and self.scope_id is None:
            raise ValidationError(
                {"scope_id": "A delegated permission requires a scope identifier."}
            )
        if not self.permission.is_delegable:
            raise ValidationError({"permission": "This permission cannot be delegated."})
        if self.approved_by_id and self.approved_by.school_id != self.school_id:
            raise ValidationError({"approved_by": "Approver must belong to this school."})

    def approve(self, actor: User) -> None:
        """Approve only by a separate same-school user with delegation authority."""
        from django.utils import timezone

        from accounts.permissions import ACCOUNT_MANAGE, effective_permissions

        if self.approval_status != self.APPROVAL_PENDING:
            raise ValidationError({"approval_status": "Only pending delegations can be approved."})
        if (
            not actor.is_active
            or actor.school_id != self.school_id
            or actor.pk in {self.delegator_id, self.delegate_id}
            or ACCOUNT_MANAGE not in effective_permissions(actor, allow_delegations=False)
        ):
            raise ValidationError({"approved_by": "Actor is not authorized to approve delegation."})
        if self.permission_id not in effective_permissions(
            self.delegator,
            scope_type=self.scope_type,
            scope_id=self.scope_id,
        ):
            raise ValidationError(
                {"delegator": "Delegator must hold the permission being delegated."}
            )
        self.approval_status = self.APPROVAL_APPROVED
        self.approved_by = actor
        self.approved_at = timezone.now()
        self.full_clean()
        self.save(update_fields=["approval_status", "approved_by", "approved_at"])

    def reject(self, actor: User) -> None:
        """Reject a pending delegation only by a separate authorized school user."""
        from django.utils import timezone

        from accounts.permissions import ACCOUNT_MANAGE, effective_permissions

        if self.approval_status != self.APPROVAL_PENDING:
            raise ValidationError({"approval_status": "Only pending delegations can be rejected."})
        if (
            not actor.is_active
            or actor.school_id != self.school_id
            or actor.pk in {self.delegator_id, self.delegate_id}
            or ACCOUNT_MANAGE not in effective_permissions(actor, allow_delegations=False)
        ):
            raise ValidationError({"approved_by": "Actor is not authorized to reject delegation."})
        self.approval_status = self.APPROVAL_REJECTED
        self.approved_by = actor
        self.approved_at = timezone.now()
        self.full_clean()
        self.save(update_fields=["approval_status", "approved_by", "approved_at"])
