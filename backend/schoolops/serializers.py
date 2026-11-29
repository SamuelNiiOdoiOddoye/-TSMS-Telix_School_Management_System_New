"""Tenant-scoped serializers shared by the operational resource APIs."""

from copy import copy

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
