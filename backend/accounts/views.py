from django.contrib.auth import get_user_model
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView

from .models import (
    CandidateProfile,
    CompanyProfile,
    PasswordResetToken,
    ProviderProfile,
    Skill,
    UserRole,
)
from notifications.emails import send_password_reset_email, send_welcome_email
from .permissions import IsCandidate, IsProvider, IsRecruiter
from .serializers import (
    CandidateProfileSerializer,
    CompanyProfileSerializer,
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
    PrimeTokenObtainPairSerializer,
    ProviderProfileSerializer,
    RegisterSerializer,
    SkillSerializer,
    UserPublicSerializer,
)

User = get_user_model()


class RegisterView(generics.CreateAPIView):
    """Inscription d'un nouvel utilisateur (Candidat, Recruteur ou Prestataire)."""

    queryset = User.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        highlights_by_role = {
            UserRole.CANDIDAT: [
                "Complétez votre profil et importez votre CV.",
                "Recevez des recommandations PrimeMatch personnalisées.",
                "Échangez directement avec les recruteurs via la messagerie.",
            ],
            UserRole.RECRUTEUR: [
                "Créez la fiche de votre entreprise.",
                "Publiez vos offres d'emploi et de stage.",
                "Contactez les candidats et suivez leurs candidatures.",
            ],
            UserRole.PRESTATAIRE: [
                "Présentez vos services professionnels.",
                "Recevez des demandes qualifiées.",
                "Discutez avec vos clients dans la messagerie.",
            ],
        }
        send_welcome_email(
            user.email,
            full_name=user.get_full_name() or user.email,
            role_label=user.get_role_display(),
            highlights=highlights_by_role.get(
                user.role,
                ["Découvrez les opportunités et services disponibles sur Prime Job."],
            ),
        )

        refresh = RefreshToken.for_user(user)
        return Response(
            {
                "user": UserPublicSerializer(user).data,
                "access": str(refresh.access_token),
                "refresh": str(refresh),
            },
            status=status.HTTP_201_CREATED,
        )


class LoginView(TokenObtainPairView):
    """Connexion JWT retournant access/refresh tokens et profil utilisateur."""

    serializer_class = PrimeTokenObtainPairSerializer
    permission_classes = [permissions.AllowAny]


class LogoutView(APIView):
    """Déconnexion avec invalidation du refresh token."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        refresh_token = request.data.get("refresh")
        if refresh_token:
            try:
                token = RefreshToken(refresh_token)
                token.blacklist()
            except Exception:
                pass
        return Response({"detail": "Déconnexion réussie."}, status=status.HTTP_200_OK)


class MeView(generics.RetrieveUpdateAPIView):
    """Consultation et mise à jour des informations personnelles de l'utilisateur connecté."""

    serializer_class = UserPublicSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user

    def retrieve(self, request, *args, **kwargs):
        user = self.get_object()
        payload = UserPublicSerializer(user).data
        if user.role == UserRole.CANDIDAT and hasattr(user, "candidate_profile"):
            payload["profile"] = CandidateProfileSerializer(user.candidate_profile).data
        elif user.role == UserRole.RECRUTEUR and hasattr(user, "company_profile"):
            payload["profile"] = CompanyProfileSerializer(user.company_profile).data
        elif user.role == UserRole.PRESTATAIRE and hasattr(user, "provider_profile"):
            payload["profile"] = ProviderProfileSerializer(user.provider_profile).data
        return Response(payload)


class CandidateProfileMeView(generics.RetrieveUpdateAPIView):
    serializer_class = CandidateProfileSerializer
    permission_classes = [IsCandidate]

    def get_object(self):
        profile, _ = CandidateProfile.objects.get_or_create(user=self.request.user)
        return profile


class CompanyProfileMeView(generics.RetrieveUpdateAPIView):
    serializer_class = CompanyProfileSerializer
    permission_classes = [IsRecruiter]

    def get_object(self):
        profile, _ = CompanyProfile.objects.get_or_create(
            owner=self.request.user,
            defaults={"name": f"Entreprise {self.request.user.last_name or 'Nouvelle'}"},
        )
        return profile


class ProviderProfileMeView(generics.RetrieveUpdateAPIView):
    serializer_class = ProviderProfileSerializer
    permission_classes = [IsProvider]

    def get_object(self):
        profile, _ = ProviderProfile.objects.get_or_create(
            user=self.request.user,
            defaults={"business_name": str(self.request.user)},
        )
        return profile


class PublicCompanyDetailView(generics.RetrieveAPIView):
    queryset = CompanyProfile.objects.select_related("owner").all()
    serializer_class = CompanyProfileSerializer
    permission_classes = [permissions.AllowAny]
    lookup_field = "slug"


class PublicCompanyListView(generics.ListAPIView):
    queryset = CompanyProfile.objects.select_related("owner").all()
    serializer_class = CompanyProfileSerializer
    permission_classes = [permissions.AllowAny]
    search_fields = ["name", "sector", "city", "description"]


class SkillListView(generics.ListCreateAPIView):
    queryset = Skill.objects.all()
    serializer_class = SkillSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    search_fields = ["name", "category"]
    pagination_class = None


class PasswordResetRequestView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = PasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"]
        user = User.objects.filter(email__iexact=email).first()
        if user:
            reset_token = PasswordResetToken.create_for_user(user)
            send_password_reset_email(user.email, reset_token.token)
        return Response(
            {"detail": "Si un compte existe avec cet email, un lien de réinitialisation a été envoyé."},
            status=status.HTTP_200_OK,
        )


class PasswordResetConfirmView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        token_obj = PasswordResetToken.objects.filter(
            token=serializer.validated_data["token"]
        ).first()
        if not token_obj or not token_obj.is_valid():
            return Response(
                {"detail": "Jeton invalide ou expiré."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        user = token_obj.user
        user.set_password(serializer.validated_data["new_password"])
        user.save()
        token_obj.is_used = True
        token_obj.save(update_fields=["is_used"])
        return Response({"detail": "Mot de passe mis à jour avec succès."})
