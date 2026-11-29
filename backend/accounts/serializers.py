"""Explicit API representations; credentials and password hashes are never serialized."""

from rest_framework import serializers

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

from accounts.models import PermissionProfile, User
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
            raise serializers.ValidationError(
                {"confirm_new_password": "Passwords do not match."}
            )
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
