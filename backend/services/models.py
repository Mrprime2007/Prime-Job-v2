from django.conf import settings
from django.db import models
from django.utils.text import slugify

from accounts.models import ProviderProfile, Skill


class ServiceOffering(models.Model):
    """Prestation proposée par un prestataire professionnel."""

    class PricingType(models.TextChoices):
        HORAIRE = "horaire", "Tarif horaire"
        FORFAIT = "forfait", "Forfait"
        SUR_DEVIS = "sur_devis", "Sur devis"

    provider = models.ForeignKey(
        ProviderProfile, on_delete=models.CASCADE, related_name="services"
    )
    title = models.CharField(max_length=180)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    domain = models.CharField(max_length=100, db_index=True)
    description = models.TextField()
    realization_conditions = models.TextField(blank=True)
    skills = models.ManyToManyField(Skill, blank=True, related_name="service_offerings")
    pricing_type = models.CharField(
        max_length=20, choices=PricingType.choices, default=PricingType.FORFAIT
    )
    price_xaf = models.PositiveIntegerField(null=True, blank=True)
    currency = models.CharField(max_length=10, default="XAF")
    city = models.CharField(max_length=100, default="Yaoundé", db_index=True)
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)
    remote_available = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Prestation de service"
        verbose_name_plural = "Prestations de services"

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.title)[:180] or "service"
            candidate_slug = base
            idx = 1
            while ServiceOffering.objects.filter(slug=candidate_slug).exclude(pk=self.pk).exists():
                idx += 1
                candidate_slug = f"{base}-{idx}"
            self.slug = candidate_slug
        if (self.latitude is None or self.longitude is None) and self.city:
            from ai_engine.geolocation import CITY_COORDINATES, _normalize_city

            coords = CITY_COORDINATES.get(_normalize_city(self.city))
            if coords:
                self.latitude, self.longitude = coords[0], coords[1]
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.title} — {self.provider}"


class ServiceRequest(models.Model):
    """Demande de prestation envoyée par un utilisateur ou visiteur à un prestataire."""

    class Status(models.TextChoices):
        NOUVELLE = "nouvelle", "Nouvelle"
        ACCEPTEE = "acceptee", "Acceptée"
        EN_COURS = "en_cours", "En cours"
        TERMINEE = "terminee", "Terminée"
        ANNULEE = "annulee", "Annulée"

    service = models.ForeignKey(
        ServiceOffering, on_delete=models.CASCADE, related_name="requests"
    )
    requester = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="sent_service_requests",
    )
    requester_name = models.CharField(max_length=120)
    requester_email = models.EmailField()
    requester_phone = models.CharField(max_length=30, blank=True)
    message = models.TextField()
    budget_xaf = models.PositiveIntegerField(null=True, blank=True)
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.NOUVELLE, db_index=True
    )
    provider_reply = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Demande de service"
        verbose_name_plural = "Demandes de services"

    def __str__(self):
        return f"Demande pour {self.service.title} ({self.requester_name})"
