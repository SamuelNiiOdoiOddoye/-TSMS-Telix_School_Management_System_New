from rest_framework import serializers

from records.models import (
    AcademicYear,
    Assessment,
    Attendance,
    AuditEvent,
    Enrollment,
    Expense,
    Payment,
    PaymentCandidate,
    SchoolClass,
    Student,
    Subject,
    Teacher,
    Term,
)


class SchoolRecordSerializer(serializers.ModelSerializer):
    class Meta:
        read_only_fields = ["id", "school", "created_at", "updated_at"]

    def create(self, validated_data):
        return self.Meta.model.objects.create(
            school_id=self.context["request"].user.school_id, **validated_data
        )


class StudentSerializer(SchoolRecordSerializer):
    class Meta(SchoolRecordSerializer.Meta):
        model = Student
        fields = "__all__"


class TeacherSerializer(SchoolRecordSerializer):
    class Meta(SchoolRecordSerializer.Meta):
        model = Teacher
        fields = "__all__"


class SubjectSerializer(SchoolRecordSerializer):
    class Meta(SchoolRecordSerializer.Meta):
        model = Subject
        fields = "__all__"


class EnrollmentSerializer(SchoolRecordSerializer):
    class Meta(SchoolRecordSerializer.Meta):
        model = Enrollment
        fields = "__all__"


class PaymentSerializer(SchoolRecordSerializer):
    class Meta(SchoolRecordSerializer.Meta):
        model = Payment
        fields = "__all__"


class AttendanceSerializer(SchoolRecordSerializer):
    class Meta(SchoolRecordSerializer.Meta):
        model = Attendance
        fields = "__all__"


class AcademicYearSerializer(SchoolRecordSerializer):
    class Meta(SchoolRecordSerializer.Meta):
        model = AcademicYear
        fields = "__all__"


class TermSerializer(SchoolRecordSerializer):
    class Meta(SchoolRecordSerializer.Meta):
        model = Term
        fields = "__all__"


class SchoolClassSerializer(SchoolRecordSerializer):
    class Meta(SchoolRecordSerializer.Meta):
        model = SchoolClass
        fields = "__all__"


class AssessmentSerializer(SchoolRecordSerializer):
    class Meta(SchoolRecordSerializer.Meta):
        model = Assessment
        fields = "__all__"


class ExpenseSerializer(SchoolRecordSerializer):
    class Meta(SchoolRecordSerializer.Meta):
        model = Expense
        fields = "__all__"


class PaymentCandidateSerializer(SchoolRecordSerializer):
    class Meta(SchoolRecordSerializer.Meta):
        model = PaymentCandidate
        fields = "__all__"
        read_only_fields = SchoolRecordSerializer.Meta.read_only_fields + ["status"]

    def create(self, validated_data):
        validated_data["status"] = PaymentCandidate.PENDING
        return super().create(validated_data)


class AuditEventSerializer(serializers.ModelSerializer):
    class Meta:
        model = AuditEvent
        fields = [
            "id",
            "school",
            "actor_id",
            "action",
            "details",
            "previous_hash",
            "event_hash",
            "occurred_at",
        ]
        read_only_fields = fields
