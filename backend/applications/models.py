from django.conf import settings
from django.db import models

from accounts.validators import validate_document_file
from opportunities.models import Opportunity


class Application(models.Model):
    """Candidature d'un candidat à une offre d'emploi ou de stage."""

    class Status(models.TextChoices):
        EN_ATTENTE = "en_attente", "En attente"
        EN_COURS_EXAMEN = "en_cours_examen", "En cours d'examen"
        PRESELECTIONNEE = "preselectionnee", "Présélectionnée"
        RETENUE = "retenue", "Retenue"
        REJETEE = "rejetee", "Rejetée"

    opportunity = models.ForeignKey(
        Opportunity, on_delete=models.CASCADE, related_name="applications"
    )
    candidate = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="applications"
    )
    cv_file = models.FileField(
        upload_to="application_cvs/",
        null=True,
        blank=True,
        validators=[validate_document_file],
    )
    extra_document = models.FileField(
        upload_to="application_docs/",
        null=True,
        blank=True,
        validators=[validate_document_file],
    )
    cover_letter = models.TextField(blank=True)
    status = models.CharField(
        max_length=25, choices=Status.choices, default=Status.EN_ATTENTE, db_index=True
    )
    match_score = models.FloatField(default=0.0)
    recruiter_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("opportunity", "candidate")
        ordering = ["-created_at"]
        verbose_name = "Candidature"
        verbose_name_plural = "Candidatures"

    def __str__(self):
        return f"{self.candidate} -> {self.opportunity.title} ({self.status})"


class ApplicationStatusHistory(models.Model):
    """Historique d'audit des transitions de statut d'une candidature."""

    application = models.ForeignKey(
        Application, on_delete=models.CASCADE, related_name="status_history"
    )
    old_status = models.CharField(max_length=25, blank=True)
    new_status = models.CharField(max_length=25)
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True
    )
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Historique de candidature"
        verbose_name_plural = "Historiques de candidatures"
