from rest_framework import serializers

from records.models import Attendance, Enrollment, Payment, Student, Subject, Teacher


class SchoolRecordSerializer(serializers.ModelSerializer):
    class Meta:
        read_only_fields = ["id", "school", "created_at", "updated_at"]

    def create(self, validated_data):
        return self.Meta.model.objects.create(school_id=self.context["request"].user.school_id, **validated_data)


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
