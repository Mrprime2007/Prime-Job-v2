from django.db.models import F
from rest_framework import generics, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response

from accounts.models import CompanyProfile, UserRole
from accounts.permissions import IsCandidate, IsRecruiterOrReadOnly
from .filters import OpportunityFilter
from .models import Opportunity, SavedOpportunity
from .serializers import OpportunitySerializer, SavedOpportunitySerializer


class OpportunityViewSet(viewsets.ModelViewSet):
    """CRUD et recherche multicritère pour les offres d'emploi et de stage."""

    serializer_class = OpportunitySerializer
    permission_classes = [IsRecruiterOrReadOnly]
    filterset_class = OpportunityFilter
    search_fields = ["title", "description", "missions", "domain", "location_city"]
    ordering_fields = ["published_at", "created_at", "views_count", "deadline"]
    lookup_field = "slug"

    def get_queryset(self):
        qs = Opportunity.objects.select_related("company", "company__owner", "created_by").prefetch_related(
            "required_skills"
        )
        user = self.request.user
        # Les actions de lecture publique et le toggle des favoris doivent pouvoir
        # retrouver une offre publiée que l'utilisateur n'a pas créée lui-même.
        if self.action in ("list", "retrieve", "toggle_save"):
            if user.is_authenticated and user.role == UserRole.ADMIN:
                return qs
            if user.is_authenticated and user.role == UserRole.RECRUTEUR:
                if self.request.query_params.get("mine") == "true":
                    return qs.filter(created_by=user)
            return qs.filter(status=Opportunity.Status.PUBLIEE)
        if user.is_authenticated and user.role == UserRole.ADMIN:
            return qs
        if user.is_authenticated:
            return qs.filter(created_by=user)
        return qs.none()

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        Opportunity.objects.filter(pk=instance.pk).update(views_count=F("views_count") + 1)
        instance.refresh_from_db()
        serializer = self.get_serializer(instance)
        return Response(serializer.data)

    def perform_create(self, serializer):
        company, _ = CompanyProfile.objects.get_or_create(
            owner=self.request.user,
            defaults={"name": f"Entreprise {self.request.user.last_name or 'Recruteur'}"},
        )
        serializer.save(company=company, created_by=self.request.user)

    def perform_update(self, serializer):
        obj = self.get_object()
        if obj.created_by != self.request.user and self.request.user.role != UserRole.ADMIN:
            raise PermissionDenied("Vous ne pouvez modifier que vos propres offres.")
        serializer.save()

    def perform_destroy(self, instance):
        if instance.created_by != self.request.user and self.request.user.role != UserRole.ADMIN:
            raise PermissionDenied("Vous ne pouvez supprimer que vos propres offres.")
        instance.delete()

    @action(detail=True, methods=["post"], permission_classes=[IsRecruiterOrReadOnly])
    def change_status(self, request, slug=None):
        opportunity = self.get_object()
        if opportunity.created_by != request.user and request.user.role != UserRole.ADMIN:
            raise PermissionDenied("Action non autorisée sur cette offre.")
        new_status = request.data.get("status")
        valid_statuses = {choice[0] for choice in Opportunity.Status.choices}
        if new_status not in valid_statuses:
            return Response(
                {"detail": f"Statut invalide. Valeurs possibles : {sorted(valid_statuses)}"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        opportunity.status = new_status
        opportunity.save()
        return Response(self.get_serializer(opportunity).data)

    @action(detail=True, methods=["post"], permission_classes=[IsCandidate])
    def toggle_save(self, request, slug=None):
        opportunity = self.get_object()
        existing = SavedOpportunity.objects.filter(
            user=request.user, opportunity=opportunity
        ).first()
        if existing:
            existing.delete()
            return Response({"saved": False})
        SavedOpportunity.objects.create(user=request.user, opportunity=opportunity)
        return Response({"saved": True}, status=status.HTTP_201_CREATED)


class SavedOpportunityListView(generics.ListAPIView):
    """Liste des opportunités sauvegardées par le candidat connecté."""

    serializer_class = SavedOpportunitySerializer
    permission_classes = [IsCandidate]

    def get_queryset(self):
        return SavedOpportunity.objects.filter(user=self.request.user).select_related(
            "opportunity", "opportunity__company"
        )
