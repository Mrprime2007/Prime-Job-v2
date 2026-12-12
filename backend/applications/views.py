from rest_framework import generics, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response

from accounts.models import CandidateProfile, UserRole
from accounts.permissions import IsCandidate, IsRecruiterOrAdmin
from ai_engine.primematch import compute_match_score
from notifications.utils import dispatch_notification
from .models import Application, ApplicationStatusHistory
from .serializers import ApplicationSerializer, ApplicationStatusUpdateSerializer


class ApplicationViewSet(viewsets.ModelViewSet):
    """Gestion des candidatures côté candidat et côté recruteur."""

    serializer_class = ApplicationSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ["status", "opportunity"]
    ordering_fields = ["created_at", "match_score", "updated_at"]

    def get_queryset(self):
        user = self.request.user
        qs = Application.objects.select_related(
            "opportunity",
            "opportunity__company",
            "candidate",
            "candidate__candidate_profile",
        ).prefetch_related(
            "status_history",
            "opportunity__required_skills",
            "candidate__candidate_profile__skills",
        )
        if user.role == UserRole.ADMIN:
            return qs
        if user.role == UserRole.RECRUTEUR:
            return qs.filter(opportunity__created_by=user)
        return qs.filter(candidate=user)

    def perform_create(self, serializer):
        user = self.request.user
        if user.role != UserRole.CANDIDAT:
            raise PermissionDenied("Seuls les candidats peuvent postuler à une opportunité.")

        opportunity = serializer.validated_data["opportunity"]
        profile, _ = CandidateProfile.objects.get_or_create(user=user)
        score_result = compute_match_score(profile, opportunity)

        application = serializer.save(
            candidate=user,
            match_score=score_result["total_score"],
        )
        ApplicationStatusHistory.objects.create(
            application=application,
            old_status="",
            new_status=Application.Status.EN_ATTENTE,
            changed_by=user,
            comment="Candidature soumise.",
        )
        dispatch_notification(
            recipient=opportunity.created_by,
            notification_type="NOUVELLE_CANDIDATURE",
            title=f"Nouvelle candidature : {opportunity.title}",
            message=f"{user} a postulé à votre offre « {opportunity.title} » (Score PrimeMatch : {application.match_score}%).",
            link="/espace/recruteur",
            metadata={"application_id": application.id, "opportunity_id": opportunity.id},
            send_email=True,
        )

    @action(detail=True, methods=["patch", "post"], permission_classes=[IsRecruiterOrAdmin])
    def update_status(self, request, pk=None):
        application = self.get_object()
        if (
            application.opportunity.created_by != request.user
            and request.user.role != UserRole.ADMIN
        ):
            raise PermissionDenied("Vous ne pouvez modifier que les candidatures de vos propres offres.")

        serializer = ApplicationStatusUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        old_status = application.status
        new_status = serializer.validated_data["status"]
        comment = serializer.validated_data.get("comment", "")
        notes = serializer.validated_data.get("recruiter_notes")

        application.status = new_status
        if notes is not None:
            application.recruiter_notes = notes
        application.save()

        ApplicationStatusHistory.objects.create(
            application=application,
            old_status=old_status,
            new_status=new_status,
            changed_by=request.user,
            comment=comment,
        )

        dispatch_notification(
            recipient=application.candidate,
            notification_type="STATUT_CANDIDATURE",
            title=f"Mise à jour de candidature : {application.opportunity.title}",
            message=f"Votre candidature est passée au statut « {application.get_status_display()} ».",
            link="/espace/candidat",
            metadata={"application_id": application.id, "new_status": new_status},
            send_email=True,
        )
        application.refresh_from_db()
        return Response(ApplicationSerializer(application, context={"request": request}).data)

    def destroy(self, request, *args, **kwargs):
        application = self.get_object()
        if application.candidate != request.user and request.user.role != UserRole.ADMIN:
            raise PermissionDenied("Seul le candidat peut retirer sa candidature.")
        return super().destroy(request, *args, **kwargs)
