from django.core.management.base import BaseCommand

from accounts.models import Skill
from moderation.models import PlatformSetting


class Command(BaseCommand):
    help = "Initialise les données de référence (compétences et paramètres PrimeMatch) sans comptes simulés."

    def handle(self, *args, **options):
        PlatformSetting.objects.get_or_create(
            key="primematch_weights",
            defaults={
                "value": {"skills": 0.70, "experience": 0.20, "location": 0.10},
                "description": "Pondération PrimeMatch (compétences / expérience / localisation).",
            },
        )

        skills_seed = [
            ("Python", "Backend"),
            ("Django", "Backend"),
            ("Django REST Framework", "Backend"),
            ("PostgreSQL", "Base de données"),
            ("React", "Frontend"),
            ("Next.js", "Frontend"),
            ("TypeScript", "Frontend"),
            ("Docker", "DevOps"),
            ("Figma", "Design"),
            ("Marketing digital", "Marketing"),
            ("Comptabilité", "Finance"),
            ("Excel", "Bureautique"),
            ("Power BI", "Data"),
            ("Gestion de projet", "Management"),
            ("Réseaux", "Infrastructure"),
        ]
        for name, cat in skills_seed:
            Skill.objects.get_or_create(name=name, defaults={"category": cat})

        self.stdout.write(
            self.style.SUCCESS("Référentiel de compétences et paramètres Prime Job V2 initialisés.")
        )
