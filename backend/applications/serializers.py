from rest_framework import serializers

from accounts.serializers import CandidateProfileSerializer, UserPublicSerializer
from opportunities.models import Opportunity
from opportunities.serializers import OpportunitySerializer
from .models import Application, ApplicationStatusHistory


class ApplicationStatusHistorySerializer(serializers.ModelSerializer):
    changed_by_name = serializers.SerializerMethodField()

    class Meta:
        model = ApplicationStatusHistory
        fields = ["id", "old_status", "new_status", "changed_by_name", "comment", "created_at"]

    def get_changed_by_name(self, obj):
        return str(obj.changed_by) if obj.changed_by else "Système"


class ApplicationSerializer(serializers.ModelSerializer):
    opportunity_detail = OpportunitySerializer(source="opportunity", read_only=True)
    candidate_detail = UserPublicSerializer(source="candidate", read_only=True)
    candidate_profile = serializers.SerializerMethodField()
    status_history = ApplicationStatusHistorySerializer(many=True, read_only=True)
    opportunity_id = serializers.PrimaryKeyRelatedField(
        queryset=Opportunity.objects.filter(status=Opportunity.Status.PUBLIEE),
        source="opportunity",
        write_only=True,
    )

    class Meta:
        model = Application
        fields = [
            "id",
            "opportunity_id",
            "opportunity_detail",
            "candidate_detail",
            "candidate_profile",
            "cv_file",
            "extra_document",
            "cover_letter",
            "status",
            "match_score",
            "recruiter_notes",
            "status_history",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "status", "match_score", "recruiter_notes", "created_at", "updated_at"]

    def get_candidate_profile(self, obj):
        profile = getattr(obj.candidate, "candidate_profile", None)
        if not profile:
            return None
        return CandidateProfileSerializer(profile).data

    def validate(self, attrs):
        request = self.context.get("request")
        opportunity = attrs.get("opportunity")
        if request and opportunity:
            if Application.objects.filter(
                opportunity=opportunity, candidate=request.user
            ).exists():
                raise serializers.ValidationError(
                    "Vous avez déjà soumis une candidature pour cette opportunité."
                )
        return attrs


class ApplicationStatusUpdateSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=Application.Status.choices)
    comment = serializers.CharField(required=False, allow_blank=True)
    recruiter_notes = serializers.CharField(required=False, allow_blank=True)
