from rest_framework import serializers

from accounts.models import UserRole
from accounts.serializers import CompanyProfileSerializer, SkillSerializer, resolve_skills
from .models import Opportunity, SavedOpportunity


class OpportunitySerializer(serializers.ModelSerializer):
    company = CompanyProfileSerializer(read_only=True)
    required_skills = SkillSerializer(many=True, read_only=True)
    skill_names = serializers.ListField(
        child=serializers.CharField(max_length=80),
        write_only=True,
        required=False,
    )
    applications_count = serializers.SerializerMethodField()
    is_saved = serializers.SerializerMethodField()
    match_score = serializers.SerializerMethodField()

    class Meta:
        model = Opportunity
        fields = [
            "id",
            "opportunity_type",
            "company",
            "title",
            "slug",
            "domain",
            "description",
            "missions",
            "special_conditions",
            "required_skills",
            "skill_names",
            "experience_level",
            "min_experience_years",
            "education_level",
            "location_city",
            "location_country",
            "latitude",
            "longitude",
            "work_mode",
            "contract_type",
            "salary_min",
            "salary_max",
            "currency",
            "internship_type",
            "duration_months",
            "stipend_xaf",
            "status",
            "deadline",
            "views_count",
            "applications_count",
            "is_saved",
            "match_score",
            "published_at",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "slug", "views_count", "published_at", "created_at", "updated_at"]

    def get_applications_count(self, obj):
        return obj.applications.count()

    def get_is_saved(self, obj):
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return False
        return obj.saved_by.filter(user=request.user).exists()

    def get_match_score(self, obj):
        request = self.context.get("request")
        if (
            not request
            or not request.user.is_authenticated
            or request.user.role != UserRole.CANDIDAT
            or not hasattr(request.user, "candidate_profile")
        ):
            return None
        from ai_engine.primematch import compute_match_score

        return compute_match_score(request.user.candidate_profile, obj)["total_score"]

    def validate(self, attrs):
        opp_type = attrs.get(
            "opportunity_type",
            getattr(self.instance, "opportunity_type", Opportunity.OpportunityType.EMPLOI),
        )
        if opp_type == Opportunity.OpportunityType.EMPLOI:
            contract = attrs.get("contract_type", getattr(self.instance, "contract_type", ""))
            if not contract:
                attrs["contract_type"] = Opportunity.ContractType.CDI
        elif opp_type == Opportunity.OpportunityType.STAGE:
            intern_type = attrs.get(
                "internship_type", getattr(self.instance, "internship_type", "")
            )
            if not intern_type:
                attrs["internship_type"] = Opportunity.InternshipType.ACADEMIQUE
        return attrs

    def create(self, validated_data):
        skill_names = validated_data.pop("skill_names", [])
        opp = Opportunity.objects.create(**validated_data)
        if skill_names:
            opp.required_skills.set(resolve_skills(skill_names))
        return opp

    def update(self, instance, validated_data):
        skill_names = validated_data.pop("skill_names", None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        if skill_names is not None:
            instance.required_skills.set(resolve_skills(skill_names))
        return instance


class SavedOpportunitySerializer(serializers.ModelSerializer):
    opportunity = OpportunitySerializer(read_only=True)

    class Meta:
        model = SavedOpportunity
        fields = ["id", "opportunity", "created_at"]
