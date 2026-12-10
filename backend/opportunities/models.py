from django.conf import settings
from django.db import models
from django.utils import timezone
from django.utils.text import slugify

from accounts.models import CompanyProfile, Skill


class Opportunity(models.Model):
    """Opportunité professionnelle : offre d'emploi ou proposition de stage."""

    class OpportunityType(models.TextChoices):
        EMPLOI = "EMPLOI", "Offre d'emploi"
        STAGE = "STAGE", "Stage"

    class ContractType(models.TextChoices):
        CDI = "CDI", "CDI"
        CDD = "CDD", "CDD"
        FREELANCE = "FREELANCE", "Freelance / Consultant"
        TEMPS_PARTIEL = "TEMPS_PARTIEL", "Temps partiel"

    class InternshipType(models.TextChoices):
        ACADEMIQUE = "academique", "Stage académique"
        PROFESSIONNEL = "professionnel", "Stage professionnel"
        PREPROFESSIONNEL = "preprofessionnel", "Stage préprofessionnel"

    class ExperienceLevel(models.TextChoices):
        SANS_EXPERIENCE = "sans_experience", "Sans expérience / Étudiant"
        JUNIOR = "junior", "Junior (1-2 ans)"
        INTERMEDIAIRE = "intermediaire", "Intermédiaire (3-5 ans)"
        SENIOR = "senior", "Senior (5+ ans)"

    class WorkMode(models.TextChoices):
        PRESENTIEL = "presentiel", "Présentiel"
        HYBRIDE = "hybride", "Hybride"
        TELETRAVAIL = "teletravail", "Télétravail"

    class Status(models.TextChoices):
        BROUILLON = "brouillon", "Brouillon"
        PUBLIEE = "publiee", "Publiée"
        CLOTUREE = "cloturee", "Clôturée"
        ARCHIVEE = "archivee", "Archivée"

    opportunity_type = models.CharField(
        max_length=15, choices=OpportunityType.choices, default=OpportunityType.EMPLOI, db_index=True
    )
    company = models.ForeignKey(
        CompanyProfile, on_delete=models.CASCADE, related_name="opportunities"
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="created_opportunities"
    )
    title = models.CharField(max_length=180)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    domain = models.CharField(max_length=100, db_index=True)
    description = models.TextField()
    missions = models.TextField(blank=True)
    special_conditions = models.TextField(blank=True)

    required_skills = models.ManyToManyField(Skill, blank=True, related_name="opportunities")
    experience_level = models.CharField(
        max_length=20,
        choices=ExperienceLevel.choices,
        default=ExperienceLevel.JUNIOR,
        db_index=True,
    )
    min_experience_years = models.PositiveSmallIntegerField(default=0)
    education_level = models.CharField(max_length=80, blank=True, default="Licence / Bac+3")

    location_city = models.CharField(max_length=100, default="Yaoundé", db_index=True)
    location_country = models.CharField(max_length=100, default="Cameroun")
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)
    work_mode = models.CharField(
        max_length=20, choices=WorkMode.choices, default=WorkMode.PRESENTIEL
    )

    # Champs spécifiques emploi
    contract_type = models.CharField(
        max_length=20, choices=ContractType.choices, blank=True, db_index=True
    )
    salary_min = models.PositiveIntegerField(null=True, blank=True)
    salary_max = models.PositiveIntegerField(null=True, blank=True)
    currency = models.CharField(max_length=10, default="XAF")

    # Champs spécifiques stage
    internship_type = models.CharField(
        max_length=25, choices=InternshipType.choices, blank=True, db_index=True
    )
    duration_months = models.PositiveSmallIntegerField(null=True, blank=True)
    stipend_xaf = models.PositiveIntegerField(null=True, blank=True)

    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.PUBLIEE, db_index=True
    )
    deadline = models.DateField(null=True, blank=True)
    views_count = models.PositiveIntegerField(default=0)
    published_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-published_at", "-created_at"]
        verbose_name = "Opportunité"
        verbose_name_plural = "Opportunités"

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.title)[:180] or "opportunite"
            candidate_slug = base
            idx = 1
            while Opportunity.objects.filter(slug=candidate_slug).exclude(pk=self.pk).exists():
                idx += 1
                candidate_slug = f"{base}-{idx}"
            self.slug = candidate_slug
        if self.status == self.Status.PUBLIEE and self.published_at is None:
            self.published_at = timezone.now()
        if (self.latitude is None or self.longitude is None) and self.location_city:
            from ai_engine.geolocation import CITY_COORDINATES, _normalize_city

            coords = CITY_COORDINATES.get(_normalize_city(self.location_city))
            if coords:
                self.latitude, self.longitude = coords[0], coords[1]
        super().save(*args, **kwargs)

    def __str__(self):
        return f"[{self.opportunity_type}] {self.title} — {self.company.name}"


class SavedOpportunity(models.Model):
    """Opportunité sauvegardée en favori par un candidat."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="saved_opportunities"
    )
    opportunity = models.ForeignKey(
        Opportunity, on_delete=models.CASCADE, related_name="saved_by"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("user", "opportunity")
        ordering = ["-created_at"]
        verbose_name = "Opportunité favorite"
        verbose_name_plural = "Opportunités favorites"
