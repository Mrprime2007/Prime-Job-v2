"""Jeu de données de démonstration pour Prime Job V2 (idempotent)."""

from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from django.utils.text import slugify

from accounts.models import (
    CandidateProfile,
    CompanyProfile,
    ProviderProfile,
    Skill,
    UserRole,
)
from ai_engine.primematch import compute_match_score
from applications.models import Application, ApplicationStatusHistory
from opportunities.models import Opportunity, SavedOpportunity
from services.models import ServiceOffering, ServiceRequest

User = get_user_model()

DEMO_PASSWORD = "PrimeJob2026!"


class Command(BaseCommand):
    help = (
        "Crée un jeu de données de démonstration idempotent : "
        "4 comptes, 1 entreprise, 1 prestataire, 5 offres/stages, 3 services, "
        "1 candidature et 1 demande de service."
    )

    @transaction.atomic
    def handle(self, *args, **options):
        self.stdout.write("Initialisation du référentiel...")
        self._seed_reference_data()

        candidate = self._upsert_user(
            "candidat@primejob.cm",
            UserRole.CANDIDAT,
            first_name="Amina",
            last_name="Ngo",
            city="Yaoundé",
            phone="+237 6 99 00 11 22",
        )
        recruiter = self._upsert_user(
            "recruteur@primejob.cm",
            UserRole.RECRUTEUR,
            first_name="Paul",
            last_name="Mbarga",
            city="Douala",
            phone="+237 6 77 00 33 44",
        )
        provider = self._upsert_user(
            "prestataire@primejob.cm",
            UserRole.PRESTATAIRE,
            first_name="Brice",
            last_name="Fotso",
            city="Douala",
            phone="+237 6 55 00 55 66",
        )
        admin = self._upsert_user(
            "admin@primejob.cm",
            UserRole.ADMIN,
            first_name="Admin",
            last_name="PrimeJob",
            city="Yaoundé",
            is_staff=True,
            is_superuser=True,
        )

        cand_profile = self._upsert_candidate_profile(candidate)
        company = self._upsert_company(recruiter)
        provider_profile = self._upsert_provider_profile(provider)

        jobs = self._upsert_opportunities(company, recruiter)
        services = self._upsert_services(provider_profile)

        application, app_created = Application.objects.get_or_create(
            opportunity=jobs[0],
            candidate=candidate,
            defaults={
                "cover_letter": (
                    "Je souhaite rejoindre CamTech Solutions pour contribuer à des APIs "
                    "robustes en Django et poursuivre ma progression en backend."
                ),
                "status": Application.Status.EN_ATTENTE,
            },
        )
        if app_created:
            score = compute_match_score(cand_profile, jobs[0])
            application.match_score = score["total_score"]
            application.save(update_fields=["match_score"])
            ApplicationStatusHistory.objects.create(
                application=application,
                old_status="",
                new_status=Application.Status.EN_ATTENTE,
                changed_by=candidate,
                comment="Candidature de démonstration soumise.",
            )

        SavedOpportunity.objects.get_or_create(user=candidate, opportunity=jobs[1])

        ServiceRequest.objects.get_or_create(
            service=services[0],
            requester_email="client@pme.cm",
            defaults={
                "requester": recruiter,
                "requester_name": "Paul Mbarga",
                "requester_phone": "+237 6 77 00 33 44",
                "message": (
                    "Bonjour, nous souhaitons refondre le site vitrine de notre PME "
                    "avec une mise en ligne sous trois semaines."
                ),
                "budget_xaf": 300000,
                "status": ServiceRequest.Status.NOUVELLE,
            },
        )

        self.stdout.write("")
        self.stdout.write(self.style.SUCCESS("Données de démonstration prêtes."))
        self.stdout.write("")
        self.stdout.write("Comptes de test (mot de passe commun : PrimeJob2026!)")
        self.stdout.write(f"  Candidat     : {candidate.email}")
        self.stdout.write(f"  Recruteur    : {recruiter.email}")
        self.stdout.write(f"  Prestataire  : {provider.email}")
        self.stdout.write(f"  Administrateur: {admin.email}")
        self.stdout.write("")
        self.stdout.write(
            f"Contenu : {Opportunity.objects.count()} opportunités, "
            f"{ServiceOffering.objects.count()} services, "
            f"{Application.objects.count()} candidature(s), "
            f"{SavedOpportunity.objects.count()} favori(s)."
        )

    # ------------------------------------------------------------------ helpers

    def _seed_reference_data(self):
        from django.core.management import call_command

        call_command("seed_primejob", verbosity=0)

    def _upsert_user(self, email, role, **fields):
        user, _ = User.objects.update_or_create(email=email, defaults={"role": role, **fields})
        user.set_password(DEMO_PASSWORD)
        user.is_email_verified = True
        user.save()
        return user

    def _skills(self, *names):
        return list(Skill.objects.filter(name__in=names))

    def _upsert_candidate_profile(self, user):
        profile, _ = CandidateProfile.objects.get_or_create(user=user)
        profile.headline = "Développeuse backend Python / Django junior"
        profile.bio = (
            "Amina conçoit des APIs Django REST et aime les interfaces sobres et accessibles. "
            "Elle recherche un CDI ou un stage professionnel au Cameroun."
        )
        profile.years_of_experience = 2
        profile.education_level = CandidateProfile.EducationLevel.LICENCE
        profile.desired_locations = ["Yaoundé", "Douala", "Télétravail"]
        profile.desired_contract_types = ["CDI", "Stage", "Freelance"]
        profile.languages = ["Français", "Anglais"]
        profile.availability = CandidateProfile.Availability.IMMEDIATE
        profile.portfolio_url = "https://amina-ngo.example.com"
        profile.save()
        profile.skills.set(self._skills("Python", "Django", "Django REST Framework", "PostgreSQL", "React"))
        return profile

    def _upsert_company(self, owner):
        company, _ = CompanyProfile.objects.get_or_create(
            owner=owner, defaults={"name": "CamTech Solutions"}
        )
        company.name = "CamTech Solutions"
        company.sector = "Technologies & Logiciel"
        company.company_size = "50-200 employés"
        company.description = (
            "CamTech Solutions accompagne les entreprises d'Afrique centrale dans leur "
            "transformation digitale : plateformes web, data et intégrations métier."
        )
        company.website = "https://camtech.example.com"
        company.city = "Douala"
        company.country = "Cameroun"
        company.is_verified = True
        company.verified_at = company.verified_at or timezone.now()
        company.save()
        return company

    def _upsert_provider_profile(self, user):
        profile, _ = ProviderProfile.objects.get_or_create(user=user)
        profile.business_name = "Studio Brice"
        profile.headline = "Designer produit & développeur front-end freelance"
        profile.bio = (
            "Studio Brice conçoit des identités visuelles et des sites vitrines rapides, "
            "avec un focus sur l'expérience mobile."
        )
        profile.intervention_domains = ["Design", "Développement Web", "Marketing digital"]
        profile.years_of_experience = 6
        profile.hourly_rate_xaf = 25000
        profile.whatsapp_number = "+237 6 55 00 55 66"
        profile.city = "Douala"
        profile.country = "Cameroun"
        profile.is_verified = True
        profile.save()
        profile.skills.set(self._skills("Figma", "Next.js", "React", "Marketing digital"))
        return profile

    def _upsert_opportunity(self, title, *, skill_names, **fields):
        slug = slugify(title)[:180]
        opportunity, _ = Opportunity.objects.update_or_create(
            slug=slug, defaults={**fields, "title": title}
        )
        opportunity.required_skills.set(self._skills(*skill_names))
        return opportunity

    def _upsert_opportunities(self, company, recruiter):
        deadline = timezone.localdate() + timedelta(days=45)
        common = {
            "company": company,
            "created_by": recruiter,
            "status": Opportunity.Status.PUBLIEE,
            "deadline": deadline,
            "location_country": "Cameroun",
        }

        backend = self._upsert_opportunity(
            "Développeur Backend Python / Django",
            opportunity_type=Opportunity.OpportunityType.EMPLOI,
            domain="Informatique & Logiciel",
            description=(
                "Nous recherchons un développeur backend pour concevoir et maintenir les APIs "
                "de notre plateforme utilisée par plusieurs milliers d'utilisateurs."
            ),
            missions=(
                "Concevoir des endpoints Django REST ; modéliser PostgreSQL ; écrire des tests ; "
                "participer aux revues de code et aux choix d'architecture."
            ),
            experience_level=Opportunity.ExperienceLevel.JUNIOR,
            min_experience_years=1,
            location_city="Douala",
            work_mode=Opportunity.WorkMode.HYBRIDE,
            contract_type=Opportunity.ContractType.CDI,
            salary_min=450000,
            salary_max=650000,
            skill_names=["Python", "Django", "Django REST Framework", "PostgreSQL", "Docker"],
            **common,
        )

        data = self._upsert_opportunity(
            "Data Analyst Junior",
            opportunity_type=Opportunity.OpportunityType.EMPLOI,
            domain="Data & Analytics",
            description=(
                "Rejoignez l'équipe data pour transformer les données produits en tableaux de bord "
                "actionnables pour les équipes métier."
            ),
            missions=(
                "Nettoyer et modéliser les données ; construire des rapports Power BI ; "
                "automatiser la production d'indicateurs mensuels."
            ),
            experience_level=Opportunity.ExperienceLevel.JUNIOR,
            min_experience_years=1,
            location_city="Yaoundé",
            work_mode=Opportunity.WorkMode.PRESENTIEL,
            contract_type=Opportunity.ContractType.CDI,
            salary_min=350000,
            salary_max=500000,
            skill_names=["Excel", "Power BI", "PostgreSQL"],
            **common,
        )

        stage = self._upsert_opportunity(
            "Stage Marketing Digital",
            opportunity_type=Opportunity.OpportunityType.STAGE,
            domain="Marketing & Communication",
            description=(
                "Stage académique de 4 mois pour participer à la stratégie de contenu et aux "
                "campagnes digitales de CamTech Solutions."
            ),
            missions=(
                "Rédiger des contenus ; planifier les publications ; analyser les performances "
                "des campagnes ; proposer des idées créatives."
            ),
            experience_level=Opportunity.ExperienceLevel.SANS_EXPERIENCE,
            min_experience_years=0,
            location_city="Yaoundé",
            work_mode=Opportunity.WorkMode.HYBRIDE,
            internship_type=Opportunity.InternshipType.ACADEMIQUE,
            duration_months=4,
            stipend_xaf=75000,
            skill_names=["Marketing digital"],
            **common,
        )

        freelance = self._upsert_opportunity(
            "UI/UX Designer Freelance",
            opportunity_type=Opportunity.OpportunityType.EMPLOI,
            domain="Design",
            description=(
                "Mission freelance pour repenser le parcours d'inscription de notre application "
                "mobile et livrer un design system cohérent."
            ),
            missions=(
                "Auditer l'existant ; produire des wireframes et prototypes Figma ; "
                "documenter les composants du design system."
            ),
            experience_level=Opportunity.ExperienceLevel.INTERMEDIAIRE,
            min_experience_years=3,
            location_city="Douala",
            work_mode=Opportunity.WorkMode.TELETRAVAIL,
            contract_type=Opportunity.ContractType.FREELANCE,
            skill_names=["Figma"],
            **common,
        )

        stage_dev = self._upsert_opportunity(
            "Stage Développement Web Next.js",
            opportunity_type=Opportunity.OpportunityType.STAGE,
            domain="Informatique & Logiciel",
            description=(
                "Stage préprofessionnel de 6 mois au sein de l'équipe front-end : "
                "développement de composants React et intégration d'APIs REST."
            ),
            missions=(
                "Développer des pages Next.js ; intégrer les maquettes Figma ; "
                "améliorer l'accessibilité et les performances."
            ),
            experience_level=Opportunity.ExperienceLevel.SANS_EXPERIENCE,
            min_experience_years=0,
            location_city="Douala",
            work_mode=Opportunity.WorkMode.TELETRAVAIL,
            internship_type=Opportunity.InternshipType.PREPROFESSIONNEL,
            duration_months=6,
            stipend_xaf=100000,
            skill_names=["React", "Next.js", "TypeScript"],
            **common,
        )

        return [backend, data, stage, freelance, stage_dev]

    def _upsert_service(self, provider, title, **fields):
        slug = slugify(title)[:180]
        service, _ = ServiceOffering.objects.update_or_create(
            slug=slug, defaults={**fields, "title": title, "provider": provider}
        )
        return service

    def _upsert_services(self, provider):
        common = {"currency": "XAF", "is_active": True}

        site = self._upsert_service(
            provider,
            "Création de site vitrine Next.js",
            domain="Développement Web",
            description=(
                "Site vitrine rapide, responsive et optimisé SEO, livré avec un back-office "
                "simple pour modifier vos contenus."
            ),
            realization_conditions="Brief validé, contenus fournis, 3 allers-retours inclus.",
            pricing_type=ServiceOffering.PricingType.FORFAIT,
            price_xaf=250000,
            city="Douala",
            remote_available=True,
            **common,
        )
        site.skills.set(self._skills("Next.js", "React", "TypeScript"))

        brand = self._upsert_service(
            provider,
            "Identité visuelle & maquettes Figma",
            domain="Design",
            description=(
                "Logo, palette, typographies et maquettes des écrans clés pour lancer votre "
                "marque avec une image cohérente."
            ),
            realization_conditions="Deux pistes créatives proposées, livraison sous 15 jours.",
            pricing_type=ServiceOffering.PricingType.FORFAIT,
            price_xaf=180000,
            city="Yaoundé",
            remote_available=True,
            **common,
        )
        brand.skills.set(self._skills("Figma"))

        seo = self._upsert_service(
            provider,
            "Audit SEO & optimisation de contenu",
            domain="Marketing digital",
            description=(
                "Audit technique et éditorial, recommandations priorisées et optimisation de "
                "vos pages pour gagner en visibilité."
            ),
            realization_conditions="Accès aux outils analytiques requis.",
            pricing_type=ServiceOffering.PricingType.SUR_DEVIS,
            price_xaf=120000,
            city="Douala",
            remote_available=True,
            **common,
        )
        seo.skills.set(self._skills("Marketing digital"))

        return [site, brand, seo]
