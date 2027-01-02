from datetime import timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.utils import timezone
from django.conf import settings
from rest_framework import serializers, status
from rest_framework.exceptions import APIException
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from notifications.emails import send_verification_email

from .models import (
    CandidateProfile,
    CompanyProfile,
    EmailVerificationCode,
    ProviderProfile,
    Skill,
    UserRole,
)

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
            "privacy_settings",
            "notification_settings",
            "accepted_privacy_policy",
            "accepted_privacy_policy_at",
        ]
        read_only_fields = ["id", "email", "role", "is_email_verified", "is_active", "created_at", "accepted_privacy_policy_at"]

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
            "cover_image",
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
            "logo",
            "cover_image",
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
    accepted_privacy_policy = serializers.BooleanField(write_only=True)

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
            "accepted_privacy_policy",
        ]
        # Désactive l'UniqueValidator automatique de DRF : validate_email gère
        # finement le cas des comptes inactifs non vérifiés (réinscription possible).
        extra_kwargs = {"email": {"validators": []}}

    def validate_email(self, value):
        email = User.objects.normalize_email(value).strip().lower()
        existing = User.objects.filter(email__iexact=email).first()
        # On ne bloque que les comptes réellement activés. Un compte inactif/non vérifié
        # peut être réinscrit pour recevoir un nouveau code (évite le blocage définitif).
        if existing and (existing.is_active or existing.is_email_verified):
            raise serializers.ValidationError(
                "Un compte existe déjà avec cette adresse email. Connectez-vous ou réinitialisez votre mot de passe."
            )
        return email

    def validate_role(self, value):
        if value == UserRole.ADMIN:
            raise serializers.ValidationError("Impossible de créer un compte administrateur via l'inscription publique.")
        return value

    def _ensure_profile(self, user, company_name="", business_name=""):
        if user.role == UserRole.CANDIDAT:
            CandidateProfile.objects.get_or_create(user=user)
        elif user.role == UserRole.RECRUTEUR:
            CompanyProfile.objects.get_or_create(
                owner=user,
                defaults={
                    "name": company_name or f"Entreprise {user.last_name or user.email.split('@')[0]}",
                    "city": user.city or "Douala",
                    "country": user.country or "Cameroun",
                },
            )
        elif user.role == UserRole.PRESTATAIRE:
            ProviderProfile.objects.get_or_create(
                user=user,
                defaults={
                    "business_name": business_name or str(user),
                    "city": user.city or "Yaoundé",
                    "country": user.country or "Cameroun",
                },
            )

    def create(self, validated_data):
        company_name = (validated_data.pop("company_name", "") or "").strip()
        business_name = (validated_data.pop("business_name", "") or "").strip()
        accepted = bool(validated_data.pop("accepted_privacy_policy", False))
        password = validated_data.pop("password")
        if not accepted:
            raise serializers.ValidationError({"accepted_privacy_policy": "Vous devez accepter la politique de confidentialité pour créer un compte."})

        email = validated_data["email"]
        existing = User.objects.filter(email__iexact=email).first()
        if existing and not existing.is_active and not existing.is_email_verified:
            # Réinscription d'un compte en attente : on met à jour ses infos et son mot de passe.
            for field in ("first_name", "last_name", "phone", "city", "country"):
                if field in validated_data:
                    setattr(existing, field, validated_data[field])
            existing.set_password(password)
            existing.accepted_privacy_policy = True
            existing.accepted_privacy_policy_at = timezone.now()
            existing.save()
            self._ensure_profile(existing, company_name, business_name)
            return existing

        # Le compte reste inactif jusqu'à la vérification du code envoyé par email.
        user = User.objects.create_user(
            password=password,
            is_active=False,
            is_email_verified=False,
            accepted_privacy_policy=True,
            accepted_privacy_policy_at=timezone.now(),
            **validated_data,
        )
        self._ensure_profile(user, company_name, business_name)
        return user


class EmailNotVerifiedException(APIException):
    status_code = status.HTTP_403_FORBIDDEN
    default_detail = "Votre adresse email n'est pas encore vérifiée."
    default_code = "email_not_verified"

    def __init__(self, email):
        super().__init__(
            {
                "detail": (
                    "Votre adresse email n'est pas encore vérifiée. "
                    "Un code de vérification vous a été envoyé (ou est déjà en cours de validité)."
                ),
                "code": "email_not_verified",
                "email": email,
            },
            code="email_not_verified",
        )


def send_fresh_verification_code(user, cooldown_seconds: int = 45, ttl_minutes: int | None = None):
    """Crée et envoie un nouveau code OTP en respectant un court délai anti-rafale.

    Retourne True si un nouveau code a été créé et accepté par le backend email.
    """
    ttl = ttl_minutes or getattr(settings, "EMAIL_VERIFICATION_TTL_MINUTES", 10)
    recent_threshold = timezone.now() - timedelta(seconds=cooldown_seconds)
    has_recent = EmailVerificationCode.objects.filter(
        user=user, created_at__gte=recent_threshold
    ).exists()
    if has_recent:
        return False
    _, code = EmailVerificationCode.create_for_user(user, ttl_minutes=ttl)
    return bool(send_verification_email(user.email, code, ttl_minutes=ttl))


class PrimeTokenObtainPairSerializer(TokenObtainPairSerializer):
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token["role"] = user.role
        token["email"] = user.email
        token["full_name"] = str(user)
        return token

    def validate(self, attrs):
        email = str(attrs.get(self.username_field) or "").strip().lower()
        password = str(attrs.get("password") or "")
        if email and password:
            candidate = User.objects.filter(email__iexact=email).first()
            if (
                candidate is not None
                and not candidate.is_active
                and not candidate.is_email_verified
                and candidate.check_password(password)
            ):
                # Identifiants bons mais email non vérifié : on guide vers l'activation OTP
                # au lieu d'un 401 générique trompeur, avec envoi d'un nouveau code.
                send_fresh_verification_code(candidate)
                raise EmailNotVerifiedException(candidate.email)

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
