from django.contrib.auth import get_user_model
from django.db.models import Count
from django.utils import timezone
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import CompanyProfile, ProviderProfile, UserRole
from accounts.permissions import IsAdminRole
from accounts.serializers import UserPublicSerializer
from applications.models import Application
from opportunities.models import Opportunity
from services.models import ServiceOffering, ServiceRequest
from .models import PlatformSetting, Report
from .serializers import PlatformSettingSerializer, ReportResolveSerializer, ReportSerializer

User = get_user_model()


class ReportViewSet(viewsets.ModelViewSet):
    """Création de signalements par les utilisateurs et traitement par l'administrateur."""

    serializer_class = ReportSerializer

    def get_permissions(self):
        if self.action == "create":
            return [permissions.IsAuthenticated()]
        return [IsAdminRole()]

    def get_queryset(self):
        return Report.objects.select_related("reporter", "handled_by").all()

    def perform_create(self, serializer):
        serializer.save(reporter=self.request.user)

    @action(detail=True, methods=["patch", "post"], permission_classes=[IsAdminRole])
    def resolve(self, request, pk=None):
        report = self.get_object()
        serializer = ReportResolveSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        report.status = serializer.validated_data["status"]
        report.resolution_note = serializer.validated_data.get("resolution_note", "")
        report.handled_by = request.user
        report.save()
        return Response(ReportSerializer(report).data)


class PlatformSettingViewSet(viewsets.ModelViewSet):
    queryset = PlatformSetting.objects.all()
    serializer_class = PlatformSettingSerializer
    permission_classes = [IsAdminRole]
    lookup_field = "key"
    pagination_class = None


class AdminDashboardStatsView(APIView):
    """Statistiques globales et supervision pour l'administrateur."""

    permission_classes = [IsAdminRole]

    def get(self, request):
        users_by_role = dict(
            User.objects.values_list("role").annotate(total=Count("id"))
        )
        apps_by_status = dict(
            Application.objects.values_list("status").annotate(total=Count("id"))
        )
        return Response(
            {
                "users_total": User.objects.count(),
                "users_by_role": users_by_role,
                "companies_total": CompanyProfile.objects.count(),
                "companies_verified": CompanyProfile.objects.filter(is_verified=True).count(),
                "providers_total": ProviderProfile.objects.count(),
                "providers_verified": ProviderProfile.objects.filter(is_verified=True).count(),
                "opportunities_published": Opportunity.objects.filter(
                    status=Opportunity.Status.PUBLIEE
                ).count(),
                "jobs_published": Opportunity.objects.filter(
                    status=Opportunity.Status.PUBLIEE,
                    opportunity_type=Opportunity.OpportunityType.EMPLOI,
                ).count(),
                "internships_published": Opportunity.objects.filter(
                    status=Opportunity.Status.PUBLIEE,
                    opportunity_type=Opportunity.OpportunityType.STAGE,
                ).count(),
                "applications_total": Application.objects.count(),
                "applications_by_status": apps_by_status,
                "services_active": ServiceOffering.objects.filter(is_active=True).count(),
                "service_requests_total": ServiceRequest.objects.count(),
                "open_reports": Report.objects.filter(
                    status__in=[Report.Status.OUVERT, Report.Status.EN_COURS]
                ).count(),
            }
        )


class AdminUserListView(APIView):
    """Liste et gestion rapide des comptes utilisateurs par l'administrateur."""

    permission_classes = [IsAdminRole]

    def get(self, request):
        users = User.objects.all()[:100]
        return Response(UserPublicSerializer(users, many=True).data)


class AdminToggleUserActiveView(APIView):
    permission_classes = [IsAdminRole]

    def post(self, request, user_id):
        user = User.objects.filter(pk=user_id).first()
        if not user:
            return Response({"detail": "Utilisateur introuvable."}, status=status.HTTP_404_NOT_FOUND)
        if user == request.user:
            return Response(
                {"detail": "Impossible de désactiver votre propre compte administrateur."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        user.is_active = not user.is_active
        user.save(update_fields=["is_active"])
        return Response({"id": user.id, "is_active": user.is_active})


class AdminVerifyCompanyView(APIView):
    permission_classes = [IsAdminRole]

    def post(self, request, company_id):
        company = CompanyProfile.objects.filter(pk=company_id).first()
        if not company:
            return Response({"detail": "Entreprise introuvable."}, status=status.HTTP_404_NOT_FOUND)
        company.is_verified = not company.is_verified
        company.verified_at = timezone.now() if company.is_verified else None
        company.save(update_fields=["is_verified", "verified_at"])
        return Response({"id": company.id, "name": company.name, "is_verified": company.is_verified})


class AdminVerifyProviderView(APIView):
    permission_classes = [IsAdminRole]

    def post(self, request, provider_id):
        provider = ProviderProfile.objects.filter(pk=provider_id).first()
        if not provider:
            return Response({"detail": "Prestataire introuvable."}, status=status.HTTP_404_NOT_FOUND)
        provider.is_verified = not provider.is_verified
        provider.save(update_fields=["is_verified"])
        return Response({"id": provider.id, "is_verified": provider.is_verified})
