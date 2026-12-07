"""Tenant-scoped serializers shared by the operational resource APIs."""

import re
from copy import copy
from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from schoolops import models


class TenantModelSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.TenantModel
        fields = "__all__"
        read_only_fields = ("id", "school", "created_at", "updated_at")

    def get_fields(self):
        fields = super().get_fields()
        request = self.context.get("request")
        user = getattr(request, "user", None)
        if not user or not getattr(user, "is_authenticated", False):
            return fields
        for field in fields.values():
            queryset = getattr(field, "queryset", None)
            related_model = getattr(queryset, "model", None)
            if related_model is not None and any(
                item.name == "school" for item in related_model._meta.fields
            ):
                field.queryset = queryset.filter(school_id=user.school_id)
        return fields

    def validate(self, attrs):
        instance = copy(self.instance) if self.instance is not None else self.Meta.model()
        for name, value in attrs.items():
            setattr(instance, name, value)
        request = self.context.get("request")
        if request and getattr(request.user, "is_authenticated", False):
            instance.school_id = request.user.school_id
        try:
            instance.full_clean()
        except DjangoValidationError as exc:
            if hasattr(exc, "message_dict"):
                raise serializers.ValidationError(exc.message_dict) from exc
            raise serializers.ValidationError(exc.messages) from exc
        return attrs

    def create(self, validated_data):
        try:
            instance = self.Meta.model(**validated_data)
            instance.full_clean()
            instance.save()
            return instance
        except DjangoValidationError as exc:
            raise serializers.ValidationError(getattr(exc, "message_dict", exc.messages)) from exc

    def update(self, instance, validated_data):
        for name, value in validated_data.items():
            setattr(instance, name, value)
        try:
            instance.full_clean()
            instance.save()
            return instance
        except DjangoValidationError as exc:
            raise serializers.ValidationError(getattr(exc, "message_dict", exc.messages)) from exc


class StatementUploadSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.StatementUpload
        fields = (
            "id",
            "school",
            "provider",
            "original_filename",
            "storage_key",
            "media_type",
            "size_bytes",
            "sha256",
            "uploaded_by",
            "status",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "school",
            "uploaded_by",
            "status",
            "created_at",
            "updated_at",
        )
        extra_kwargs = {"storage_key": {"write_only": True}}

    def create(self, validated_data):
        instance = models.StatementUpload(**validated_data)
        try:
            instance.full_clean()
            instance.save()
            return instance
        except DjangoValidationError as exc:
            raise serializers.ValidationError(getattr(exc, "message_dict", exc.messages)) from exc


class TimezoneAwareDateTimeField(serializers.DateTimeField):
    def to_internal_value(self, value):
        if not isinstance(value, str) or not (
            value.upper().endswith("Z") or re.search(r"[+-]\d{2}:\d{2}$", value)
        ):
            raise serializers.ValidationError("Timestamp must include a timezone offset.")
        return super().to_internal_value(value)


class PreciseMoneyField(serializers.DecimalField):
    def to_internal_value(self, value):
        try:
            amount = Decimal(str(value))
            rounded = amount.quantize(Decimal("0.01"))
        except (InvalidOperation, ValueError, TypeError) as exc:
            raise serializers.ValidationError("Provide a valid decimal amount.") from exc
        if not amount.is_finite() or rounded != amount:
            raise serializers.ValidationError("Amount must have at most two decimal places.")
        return super().to_internal_value(value)


class StatementRowSerializer(serializers.Serializer):
    reference = serializers.CharField(max_length=100)
    description = serializers.CharField(max_length=500, required=False, allow_blank=True)
    student_reference = serializers.CharField(max_length=100, required=False, allow_blank=True)
    amount = PreciseMoneyField(max_digits=14, decimal_places=2)
    currency = serializers.RegexField(r"^[A-Za-z]{3}$")
    paid_at = TimezoneAwareDateTimeField()


class StatementReviewSerializer(serializers.Serializer):
    student_id = serializers.UUIDField(required=False, allow_null=True)
    amount = PreciseMoneyField(max_digits=14, decimal_places=2, required=False)
    paid_at = TimezoneAwareDateTimeField(required=False)
    source_reference = serializers.CharField(max_length=100, required=False)


def serializer_for(model, *, exclude=(), write_only=(), read_only=()):
    excluded = set(exclude)
    write_only_fields = set(write_only)
    read_only_fields = set(read_only)
    field_names = tuple(field.name for field in model._meta.fields if field.name not in excluded)
    meta = type(
        "Meta",
        (),
        {
            "model": model,
            "fields": field_names,
            "read_only_fields": (
                "id",
                "school",
                "created_at",
                "updated_at",
                *read_only_fields,
            ),
            "extra_kwargs": {name: {"write_only": True} for name in write_only_fields},
        },
    )
    return type(f"{model.__name__}Serializer", (TenantModelSerializer,), {"Meta": meta})


SERIALIZERS = {
    model.__name__: serializer_for(model)
    for model in (
        models.SchoolConfiguration,
        models.Branch,
        models.Department,
        models.StaffMember,
        models.EmploymentHistory,
        models.Student,
        models.Admission,
        models.StudentStatusHistory,
        models.AcademicYear,
        models.Term,
        models.ClassGroup,
        models.Subject,
        models.TeachingAssignment,
        models.Enrollment,
        models.AttendanceRecord,
        models.SubjectAttendance,
        models.Assessment,
        models.AssessmentResult,
        models.FeeStructure,
        models.StudentCharge,
        models.FeePayment,
        models.StatementUpload,
        models.StatementTransaction,
        models.PaymentAllocation,
        models.FeeRefund,
        models.RefundAllocation,
        models.SecureDocument,
        models.RegisteredDevice,
        models.OfflineAuthorization,
        models.BackupRecord,
        models.AuditRecord,
    )
}

SERIALIZERS["SecureDocument"] = serializer_for(models.SecureDocument, write_only=("storage_key",))
SERIALIZERS["BackupRecord"] = serializer_for(models.BackupRecord, exclude=("backup_key",))
SERIALIZERS["OfflineAuthorization"] = serializer_for(
    models.OfflineAuthorization, exclude=("token_hash",)
)
SERIALIZERS["FeeRefund"] = serializer_for(models.FeeRefund, read_only=("status",))
SERIALIZERS["StatementUpload"] = StatementUploadSerializer
