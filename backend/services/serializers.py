from rest_framework import serializers

from accounts.serializers import ProviderProfileSerializer, SkillSerializer, resolve_skills
from .models import ServiceOffering, ServiceRequest


class ServiceOfferingSerializer(serializers.ModelSerializer):
    provider = ProviderProfileSerializer(read_only=True)
    skills = SkillSerializer(many=True, read_only=True)
    skill_names = serializers.ListField(
        child=serializers.CharField(max_length=80),
        write_only=True,
        required=False,
    )
    requests_count = serializers.SerializerMethodField()

    class Meta:
        model = ServiceOffering
        fields = [
            "id",
            "provider",
            "title",
            "slug",
            "domain",
            "description",
            "realization_conditions",
            "skills",
            "skill_names",
            "pricing_type",
            "price_xaf",
            "currency",
            "city",
            "latitude",
            "longitude",
            "remote_available",
            "is_active",
            "requests_count",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "slug", "created_at", "updated_at"]

    def get_requests_count(self, obj):
        return obj.requests.count()

    def create(self, validated_data):
        skill_names = validated_data.pop("skill_names", [])
        service = ServiceOffering.objects.create(**validated_data)
        if skill_names:
            service.skills.set(resolve_skills(skill_names))
        return service

    def update(self, instance, validated_data):
        skill_names = validated_data.pop("skill_names", None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        if skill_names is not None:
            instance.skills.set(resolve_skills(skill_names))
        return instance


class ServiceRequestSerializer(serializers.ModelSerializer):
    service_title = serializers.CharField(source="service.title", read_only=True)
    service_slug = serializers.CharField(source="service.slug", read_only=True)

    class Meta:
        model = ServiceRequest
        fields = [
            "id",
            "service",
            "service_title",
            "service_slug",
            "requester",
            "requester_name",
            "requester_email",
            "requester_phone",
            "message",
            "budget_xaf",
            "status",
            "provider_reply",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "requester", "status", "provider_reply", "created_at", "updated_at"]


class ServiceRequestStatusUpdateSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=ServiceRequest.Status.choices)
    provider_reply = serializers.CharField(required=False, allow_blank=True)
