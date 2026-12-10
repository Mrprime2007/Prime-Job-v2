from rest_framework import serializers
from .models import PlatformSetting, Report


class ReportSerializer(serializers.ModelSerializer):
    reporter_email = serializers.CharField(source="reporter.email", read_only=True)

    class Meta:
        model = Report
        fields = [
            "id",
            "reporter",
            "reporter_email",
            "target_type",
            "target_id",
            "reason",
            "description",
            "status",
            "resolution_note",
            "handled_by",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "reporter", "status", "resolution_note", "handled_by", "created_at", "updated_at"]


class ReportResolveSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=Report.Status.choices)
    resolution_note = serializers.CharField(required=False, allow_blank=True)


class PlatformSettingSerializer(serializers.ModelSerializer):
    class Meta:
        model = PlatformSetting
        fields = ["id", "key", "value", "description", "updated_at"]
