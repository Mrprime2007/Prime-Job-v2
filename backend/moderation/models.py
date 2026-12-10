from django.conf import settings
from django.db import models


class Report(models.Model):
    """Signalement d'un contenu ou comportement suspect sur la plateforme."""

    class TargetType(models.TextChoices):
        OPPORTUNITY = "opportunity", "Offre / Stage"
        SERVICE = "service", "Service professionnel"
        COMPANY = "company", "Entreprise"
        USER = "user", "Utilisateur"

    class Status(models.TextChoices):
        OUVERT = "ouvert", "Ouvert"
        EN_COURS = "en_cours", "En cours d'analyse"
        RESOLU = "resolu", "Résolu"
        REJETE = "rejete", "Rejeté"

    reporter = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="filed_reports"
    )
    target_type = models.CharField(max_length=20, choices=TargetType.choices)
    target_id = models.PositiveIntegerField()
    reason = models.CharField(max_length=160)
    description = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.OUVERT)
    resolution_note = models.TextField(blank=True)
    handled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="handled_reports",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Signalement"
        verbose_name_plural = "Signalements"


class PlatformSetting(models.Model):
    """Paramètres globaux configurables de Prime Job V2."""

    key = models.CharField(max_length=80, unique=True)
    value = models.JSONField(default=dict)
    description = models.CharField(max_length=255, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Paramètre plateforme"
        verbose_name_plural = "Paramètres plateforme"

    def __str__(self):
        return self.key
