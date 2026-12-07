"""Explicit API representations; credentials and password hashes are never serialized."""

from rest_framework import serializers

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

from accounts.models import Permission, PermissionDelegation, PermissionProfile, User
from accounts.permissions import effective_permissions


class LoginSerializer(serializers.Serializer):
    school_id = serializers.UUIDField()
    email = serializers.EmailField(max_length=254)
    password = serializers.CharField(write_only=True, trim_whitespace=False, max_length=256)

    def validate_email(self, value: str) -> str:
        return value.strip().casefold()


class PasswordChangeSerializer(serializers.Serializer):
    current_password = serializers.CharField(write_only=True, trim_whitespace=False, max_length=256)
    new_password = serializers.CharField(write_only=True, trim_whitespace=False, max_length=256)
    confirm_new_password = serializers.CharField(
        write_only=True, trim_whitespace=False, max_length=256
    )

    def validate(self, attrs):
        user = self.context["request"].user
        if not user.check_password(attrs["current_password"]):
            raise serializers.ValidationError(
                {"current_password": "Current password is incorrect."}
            )
        if attrs["new_password"] != attrs["confirm_new_password"]:
            raise serializers.ValidationError({"confirm_new_password": "Passwords do not match."})
        try:
            validate_password(attrs["new_password"], user)
        except ValidationError as exc:
            raise serializers.ValidationError({"new_password": exc.messages}) from exc
        return attrs


class PermissionProfileSerializer(serializers.ModelSerializer):
    permissions = serializers.SerializerMethodField()

    class Meta:
        model = PermissionProfile
        fields = ["id", "name", "access_category", "permissions"]
        read_only_fields = fields

    def get_permissions(self, instance) -> list[str]:
        return sorted(instance.permission_catalog.values_list("code", flat=True))


class UserCreateSerializer(serializers.Serializer):
    email = serializers.EmailField(max_length=254)
    first_name = serializers.CharField(max_length=100, allow_blank=True, required=False)
    last_name = serializers.CharField(max_length=100, allow_blank=True, required=False)
    access_category = serializers.ChoiceField(
        choices=User._meta.get_field("access_category").choices
    )
    official_position = serializers.CharField(max_length=80)
    custom_position = serializers.CharField(max_length=120, allow_blank=True, required=False)
    permission_profile = serializers.UUIDField(required=False, allow_null=True)
    password = serializers.CharField(write_only=True, max_length=256, trim_whitespace=False)

    def validate(self, attrs):
        request = self.context["request"]
        profile = None
        if attrs.get("permission_profile"):
            profile = PermissionProfile.objects.filter(
                id=attrs["permission_profile"], school_id=request.user.school_id
            ).first()
            if profile is None or profile.access_category != attrs["access_category"]:
                raise serializers.ValidationError(
                    {"permission_profile": "Profile is not available for this school and category."}
                )
        attrs["permission_profile"] = profile
        candidate_values = {key: value for key, value in attrs.items() if key != "password"}
        candidate = User(school_id=request.user.school_id, **candidate_values)
        try:
            candidate.full_clean(exclude=["last_login", "password"])
            validate_password(attrs["password"], candidate)
        except ValidationError as exc:
            raise serializers.ValidationError(
                exc.message_dict if hasattr(exc, "message_dict") else {"password": exc.messages}
            ) from exc
        return attrs

    def create(self, validated_data):
        password = validated_data.pop("password")
        return User.objects.create_user(
            password=password, school=self.context["request"].user.school, **validated_data
        )


class PermissionDelegationSerializer(serializers.ModelSerializer):
    delegate = serializers.PrimaryKeyRelatedField(queryset=User.objects.all())
    permission = serializers.SlugRelatedField(slug_field="code", queryset=Permission.objects.all())

    class Meta:
        model = PermissionDelegation
        fields = [
            "id",
            "delegate",
            "permission",
            "scope_type",
            "scope_id",
            "valid_from",
            "expires_at",
            "approval_status",
            "revoked_at",
            "created_at",
        ]
        read_only_fields = ["id", "approval_status", "revoked_at", "created_at"]

    def validate(self, attrs):
        request = self.context["request"]
        delegate = attrs["delegate"]
        permission = attrs["permission"]
        if delegate.school_id != request.user.school_id or delegate.pk == request.user.pk:
            raise serializers.ValidationError(
                {"delegate": "Delegate must be another active user in this school."}
            )
        if not delegate.is_active:
            raise serializers.ValidationError({"delegate": "Delegate must be active."})
        if not permission.is_delegable:
            raise serializers.ValidationError(
                {"permission": "This permission cannot be delegated."}
            )
        return attrs

    def create(self, validated_data):
        request = self.context["request"]
        return PermissionDelegation.objects.create(
            school=request.user.school, delegator=request.user, **validated_data
        )


class AuthenticatedUserSerializer(serializers.ModelSerializer):
    school = serializers.UUIDField(source="school_id", read_only=True)
    permission_profile = serializers.UUIDField(source="permission_profile_id", read_only=True)

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "first_name",
            "last_name",
            "school",
            "access_category",
            "official_position",
            "custom_position",
            "permission_profile",
        ]
        read_only_fields = fields

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data["permissions"] = sorted(effective_permissions(instance))
        return data
