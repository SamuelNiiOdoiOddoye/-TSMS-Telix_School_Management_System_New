"""Explicit API representations; credentials and password hashes are never serialized."""

from rest_framework import serializers

from accounts.models import PermissionProfile, User


class LoginSerializer(serializers.Serializer):
    school_id = serializers.UUIDField()
    email = serializers.EmailField(max_length=254)
    password = serializers.CharField(write_only=True, trim_whitespace=False, max_length=256)

    def validate_email(self, value: str) -> str:
        return value.strip().casefold()


class PermissionProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = PermissionProfile
        fields = ["id", "name", "access_category", "permissions"]
        read_only_fields = fields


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
        profile = instance.permission_profile
        data["permissions"] = profile.permissions if profile else []
        return data
