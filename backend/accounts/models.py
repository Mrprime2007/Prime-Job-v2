import hashlib
import secrets

from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models
from django.utils import timezone
from django.utils.text import slugify

from .validators import validate_document_file, validate_image_file


class UserRole(models.TextChoices):
    CANDIDAT = "CANDIDAT", "Candidat"
    RECRUTEUR = "RECRUTEUR", "Entreprise / Recruteur"
    PRESTATAIRE = "PRESTATAIRE", "Prestataire de services"
    ADMIN = "ADMIN", "Administrateur"


class UserManager(BaseUserManager):
    """Gestionnaire personnalisé utilisant l'email comme identifiant unique."""

    use_in_migrations = True

    def _create_user(self, email, password, **extra_fields):
        if not email:
            raise ValueError("L'adresse email est obligatoire.")
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        return self._create_user(email, password, **extra_fields)

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("role", UserRole.ADMIN)
        return self._create_user(email, password, **extra_fields)


class User(AbstractUser):
    """Utilisateur principal de Prime Job V2."""

    username = None
    email = models.EmailField("adresse email", unique=True)
    role = models.CharField(
        max_length=20,
        choices=UserRole.choices,
        default=UserRole.CANDIDAT,
        db_index=True,
    )
    phone = models.CharField(max_length=30, blank=True)
    city = models.CharField(max_length=100, blank=True, default="Yaoundé")
    country = models.CharField(max_length=100, blank=True, default="Cameroun")
    avatar = models.ImageField(
        upload_to="avatars/",
        null=True,
        blank=True,
        validators=[validate_image_file],
    )
    is_email_verified = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # Paramètres & confidentialité (modifiables par l'utilisateur)
    privacy_settings = models.JSONField(default=dict, blank=True)
    notification_settings = models.JSONField(default=dict, blank=True)
    accepted_privacy_policy = models.BooleanField(default=False)
    accepted_privacy_policy_at = models.DateTimeField(null=True, blank=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["first_name", "last_name"]

    objects = UserManager()

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Utilisateur"
        verbose_name_plural = "Utilisateurs"

    def __str__(self):
        full_name = f"{self.first_name} {self.last_name}".strip()
        return full_name or self.email


class Skill(models.Model):
    """Référentiel normalisé de compétences."""

    name = models.CharField(max_length=80, unique=True)
    slug = models.SlugField(max_length=100, unique=True, blank=True)
    category = models.CharField(max_length=60, blank=True, default="Général")

    class Meta:
        ordering = ["name"]
        verbose_name = "Compétence"
        verbose_name_plural = "Compétences"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class CandidateProfile(models.Model):
    """Profil professionnel d'un candidat."""

    class EducationLevel(models.TextChoices):
        AUCUN = "aucun", "Sans diplôme requis"
        BAC = "bac", "Baccalauréat"
        BAC_2 = "bac_2", "Bac+2 (BTS / DUT)"
        LICENCE = "licence", "Licence / Bachelor (Bac+3)"
        MASTER = "master", "Master / Ingénieur (Bac+5)"
        DOCTORAT = "doctorat", "Doctorat"

    class Availability(models.TextChoices):
        IMMEDIATE = "immediate", "Immédiate"
        PREAVIS_1_MOIS = "1_mois", "Sous 1 mois"
        EN_VEILLE = "veille", "À l'écoute d'opportunités"

    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name="candidate_profile"
    )
    headline = models.CharField(max_length=160, blank=True)
    bio = models.TextField(blank=True)
    years_of_experience = models.PositiveSmallIntegerField(default=0)
    education_level = models.CharField(
        max_length=20,
        choices=EducationLevel.choices,
        default=EducationLevel.LICENCE,
    )
    skills = models.ManyToManyField(Skill, blank=True, related_name="candidates")
    desired_locations = models.JSONField(default=list, blank=True)
    desired_contract_types = models.JSONField(default=list, blank=True)
    experiences = models.JSONField(default=list, blank=True)
    education_history = models.JSONField(default=list, blank=True)
    languages = models.JSONField(default=list, blank=True)
    cv_file = models.FileField(
        upload_to="cvs/",
        null=True,
        blank=True,
        validators=[validate_document_file],
    )
    portfolio_url = models.URLField(blank=True)
    linkedin_url = models.URLField(blank=True)
    availability = models.CharField(
        max_length=20,
        choices=Availability.choices,
        default=Availability.IMMEDIATE,
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Profil candidat"
        verbose_name_plural = "Profils candidats"

    def __str__(self):
        return f"Candidat: {self.user}"


class CompanyProfile(models.Model):
    """Page entreprise gérée par un recruteur."""

    owner = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name="company_profile"
    )
    name = models.CharField(max_length=160)
    slug = models.SlugField(max_length=180, unique=True, blank=True)
    sector = models.CharField(max_length=100, blank=True)
    company_size = models.CharField(max_length=50, blank=True, default="10-50 employés")
    description = models.TextField(blank=True)
    website = models.URLField(blank=True)
    logo = models.ImageField(
        upload_to="company_logos/",
        null=True,
        blank=True,
        validators=[validate_image_file],
    )
    cover_image = models.ImageField(
        upload_to="company_covers/",
        null=True,
        blank=True,
        validators=[validate_image_file],
    )
    city = models.CharField(max_length=100, default="Douala")
    country = models.CharField(max_length=100, default="Cameroun")
    is_verified = models.BooleanField(default=False, db_index=True)
    verified_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-is_verified", "name"]
        verbose_name = "Entreprise"
        verbose_name_plural = "Entreprises"

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.name) or "entreprise"
            candidate_slug = base
            idx = 1
            while CompanyProfile.objects.filter(slug=candidate_slug).exclude(pk=self.pk).exists():
                idx += 1
                candidate_slug = f"{base}-{idx}"
            self.slug = candidate_slug
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class ProviderProfile(models.Model):
    """Profil d'un prestataire de services professionnels."""

    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name="provider_profile"
    )
    business_name = models.CharField(max_length=160, blank=True)
    headline = models.CharField(max_length=180, blank=True)
    bio = models.TextField(blank=True)
    intervention_domains = models.JSONField(default=list, blank=True)
    skills = models.ManyToManyField(Skill, blank=True, related_name="providers")
    years_of_experience = models.PositiveSmallIntegerField(default=0)
    hourly_rate_xaf = models.PositiveIntegerField(null=True, blank=True)
    whatsapp_number = models.CharField(max_length=30, blank=True)
    city = models.CharField(max_length=100, default="Yaoundé")
    country = models.CharField(max_length=100, default="Cameroun")
    portfolio_links = models.JSONField(default=list, blank=True)
    logo = models.ImageField(
        upload_to="provider_logos/",
        null=True,
        blank=True,
        validators=[validate_image_file],
    )
    cover_image = models.ImageField(
        upload_to="provider_covers/",
        null=True,
        blank=True,
        validators=[validate_image_file],
    )
    is_verified = models.BooleanField(default=False, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Profil prestataire"
        verbose_name_plural = "Profils prestataires"

    def __str__(self):
        return self.business_name or str(self.user)


class PasswordResetToken(models.Model):
    """Jeton de réinitialisation de mot de passe à usage unique."""

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="reset_tokens")
    token = models.CharField(max_length=64, unique=True, db_index=True)
    expires_at = models.DateTimeField()
    is_used = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    @classmethod
    def create_for_user(cls, user, ttl_minutes=30):
        return cls.objects.create(
            user=user,
            token=secrets.token_urlsafe(32),
            expires_at=timezone.now() + timezone.timedelta(minutes=ttl_minutes),
        )

    def is_valid(self):
        return not self.is_used and timezone.now() <= self.expires_at


class EmailVerificationCode(models.Model):
    """Code OTP à usage unique pour prouver qu'une adresse email existe."""

    MAX_ATTEMPTS = 5

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="email_verification_codes")
    code_hash = models.CharField(max_length=64, db_index=True)
    expires_at = models.DateTimeField()
    attempts = models.PositiveSmallIntegerField(default=0)
    is_used = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Code de vérification email"
        verbose_name_plural = "Codes de vérification email"

    def __str__(self):
        return f"Code email pour {self.user.email}"

    @classmethod
    def create_for_user(cls, user, ttl_minutes=10):
        """Crée un code OTP et retourne (instance, code en clair).

        Conserve les 2 codes précédents non expirés utilisables (3 codes max au
        total, fenêtre également limitée côté vue) : si l'utilisateur clique sur
        « Renvoyer » alors que le premier email est en retard, le premier code
        reste utilisable à son arrivée.
        """
        keep_ids = list(
            cls.objects.filter(user=user, is_used=False)
            .order_by("-created_at")
            .values_list("id", flat=True)[:2]
        )
        cls.objects.filter(user=user, is_used=False).exclude(id__in=keep_ids).update(is_used=True)
        code = f"{secrets.randbelow(1_000_000):06d}"
        instance = cls.objects.create(
            user=user,
            code_hash=hashlib.sha256(code.encode("utf-8")).hexdigest(),
            expires_at=timezone.now() + timezone.timedelta(minutes=ttl_minutes),
        )
        return instance, code

    def matches(self, code: str) -> bool:
        candidate = hashlib.sha256(str(code).strip().encode("utf-8")).hexdigest()
        return secrets.compare_digest(self.code_hash, candidate)

    def is_valid(self) -> bool:
        return (
            not self.is_used
            and timezone.now() <= self.expires_at
            and self.attempts < self.MAX_ATTEMPTS
        )
