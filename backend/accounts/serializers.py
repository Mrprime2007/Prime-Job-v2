from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from .models import CandidateProfile, CompanyProfile, ProviderProfile, Skill, UserRole

User = get_user_model()


class SkillSerializer(serializers.ModelSerializer):
    class Meta:
        model = Skill
        fields = ["id", "name", "slug", "category"]


def resolve_skills(skill_names):
    """Crée ou récupère les compétences à partir d'une liste de noms."""
    resolved = []
    for raw_name in skill_names:
        clean_name = raw_name.strip()
        if not clean_name:
            continue
        skill = Skill.objects.filter(name__iexact=clean_name).first()
        if not skill:
            skill = Skill.objects.create(name=clean_name)
        resolved.append(skill)
    return resolved


class UserPublicSerializer(serializers.ModelSerializer):
    full_name = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "first_name",
            "last_name",
            "full_name",
            "role",
            "phone",
            "city",
            "country",
            "avatar",
            "is_email_verified",
            "is_active",
            "created_at",
        ]
        read_only_fields = ["id", "email", "role", "is_email_verified", "is_active", "created_at"]

    def get_full_name(self, obj):
        return str(obj)


class CandidateProfileSerializer(serializers.ModelSerializer):
    skills = SkillSerializer(many=True, read_only=True)
    skill_names = serializers.ListField(
        child=serializers.CharField(max_length=80),
        write_only=True,
        required=False,
    )
    user = UserPublicSerializer(read_only=True)

    class Meta:
        model = CandidateProfile
        fields = [
            "id",
            "user",
            "headline",
            "bio",
            "years_of_experience",
            "education_level",
            "skills",
            "skill_names",
            "desired_locations",
            "desired_contract_types",
            "experiences",
            "education_history",
            "languages",
            "cv_file",
            "portfolio_url",
            "linkedin_url",
            "availability",
            "updated_at",
        ]

    def update(self, instance, validated_data):
        skill_names = validated_data.pop("skill_names", None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        if skill_names is not None:
            instance.skills.set(resolve_skills(skill_names))
        return instance


class CompanyProfileSerializer(serializers.ModelSerializer):
    owner = UserPublicSerializer(read_only=True)

    class Meta:
        model = CompanyProfile
        fields = [
            "id",
            "owner",
            "name",
            "slug",
            "sector",
            "company_size",
            "description",
            "website",
            "logo",
            "city",
            "country",
            "is_verified",
            "verified_at",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "slug", "is_verified", "verified_at", "created_at", "updated_at"]


class ProviderProfileSerializer(serializers.ModelSerializer):
    user = UserPublicSerializer(read_only=True)
    skills = SkillSerializer(many=True, read_only=True)
    skill_names = serializers.ListField(
        child=serializers.CharField(max_length=80),
        write_only=True,
        required=False,
    )

    class Meta:
        model = ProviderProfile
        fields = [
            "id",
            "user",
            "business_name",
            "headline",
            "bio",
            "intervention_domains",
            "skills",
            "skill_names",
            "years_of_experience",
            "hourly_rate_xaf",
            "whatsapp_number",
            "city",
            "country",
            "portfolio_links",
            "is_verified",
            "updated_at",
        ]
        read_only_fields = ["id", "is_verified", "updated_at"]

    def update(self, instance, validated_data):
        skill_names = validated_data.pop("skill_names", None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        if skill_names is not None:
            instance.skills.set(resolve_skills(skill_names))
        return instance


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, validators=[validate_password])
    company_name = serializers.CharField(write_only=True, required=False, allow_blank=True)
    business_name = serializers.CharField(write_only=True, required=False, allow_blank=True)

    class Meta:
        model = User
        fields = [
            "email",
            "password",
            "first_name",
            "last_name",
            "role",
            "phone",
            "city",
            "country",
            "company_name",
            "business_name",
        ]

    def validate_email(self, value):
        email = User.objects.normalize_email(value).strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise serializers.ValidationError("Un compte existe déjà avec cette adresse email.")
        return email

    def validate_role(self, value):
        if value == UserRole.ADMIN:
            raise serializers.ValidationError("Impossible de créer un compte administrateur via l'inscription publique.")
        return value

    def create(self, validated_data):
        company_name = validated_data.pop("company_name", "").strip()
        business_name = validated_data.pop("business_name", "").strip()
        password = validated_data.pop("password")
        # Le compte reste inactif jusqu'à la vérification du code envoyé par email.
        user = User.objects.create_user(
            password=password,
            is_active=False,
            is_email_verified=False,
            **validated_data,
        )

        if user.role == UserRole.CANDIDAT:
            CandidateProfile.objects.create(user=user)
        elif user.role == UserRole.RECRUTEUR:
            CompanyProfile.objects.create(
                owner=user,
                name=company_name or f"Entreprise {user.last_name or user.email.split('@')[0]}",
                city=user.city or "Douala",
                country=user.country or "Cameroun",
            )
        elif user.role == UserRole.PRESTATAIRE:
            ProviderProfile.objects.create(
                user=user,
                business_name=business_name or str(user),
                city=user.city or "Yaoundé",
                country=user.country or "Cameroun",
            )
        return user


class PrimeTokenObtainPairSerializer(TokenObtainPairSerializer):
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token["role"] = user.role
        token["email"] = user.email
        token["full_name"] = str(user)
        return token

    def validate(self, attrs):
        data = super().validate(attrs)
        data["user"] = UserPublicSerializer(self.user).data
        return data


class PasswordResetRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()


class PasswordResetConfirmSerializer(serializers.Serializer):
    token = serializers.CharField()
    new_password = serializers.CharField(validators=[validate_password])


class EmailVerificationRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()


class EmailVerificationConfirmSerializer(serializers.Serializer):
    email = serializers.EmailField()
    code = serializers.CharField(min_length=6, max_length=6)

    def validate_code(self, value):
        code = value.strip()
        if not code.isdigit():
            raise serializers.ValidationError("Le code doit contenir 6 chiffres.")
        return code
