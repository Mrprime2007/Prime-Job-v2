"""Réinitialise la plateforme : supprime les données de démonstration et les comptes.

Le compte administrateur conservé garde son email, son mot de passe et son rôle.
Le référentiel de compétences et la pondération PrimeMatch sont ensuite restaurés.
"""

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError

# Champs recopiés après le flush (tout sauf l'identifiant et l'avatar binaire).
PRESERVED_FIELDS = (
    "password",
    "email",
    "first_name",
    "last_name",
    "role",
    "phone",
    "city",
    "country",
    "is_email_verified",
    "is_staff",
    "is_superuser",
    "is_active",
    "date_joined",
    "last_login",
)


class Command(BaseCommand):
    help = (
        "Supprime toutes les données métier et tous les comptes, "
        "en conservant un administrateur et le référentiel de compétences."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--keep-email",
            default="admin@primejob.cm",
            help="Email de l'administrateur à conserver (par défaut admin@primejob.cm).",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Affiche un résumé sans rien supprimer.",
        )
        parser.add_argument(
            "--no-seed",
            action="store_true",
            help="Ne pas restaurer le référentiel de compétences après le nettoyage.",
        )

    def handle(self, *args, **options):
        User = get_user_model()
        keep_email = options["keep_email"].strip()
        keep_user = User.objects.filter(email__iexact=keep_email).first()

        if keep_user is None:
            raise CommandError(f"Aucun compte trouvé pour {keep_email}.")
        if not keep_user.is_superuser and keep_user.role != "ADMIN":
            raise CommandError(
                f"{keep_email} n'est pas administrateur : choisissez un compte admin à conserver."
            )

        snapshot = {
            field: getattr(keep_user, field)
            for field in PRESERVED_FIELDS
            if hasattr(keep_user, field)
        }

        summary = (
            f"Comptes : {User.objects.count()} | "
            f"Admin conservé : {keep_user.email}"
        )

        if options["dry_run"]:
            self.stdout.write(self.style.WARNING("Simulation uniquement — aucune suppression."))
            self.stdout.write(summary)
            return

        call_command("flush", interactive=False, verbosity=0)

        restored = User(**snapshot)
        restored.save()

        if not options["no_seed"]:
            call_command("seed_primejob", verbosity=0)

        self.stdout.write(self.style.SUCCESS("Nettoyage terminé."))
        self.stdout.write(f"Compte conservé : {restored.email} (administrateur).")
        self.stdout.write(
            "Données supprimées : offres, stages, services, candidatures, messages, "
            "notifications, signalements, favoris et tous les autres comptes."
        )
        if not options["no_seed"]:
            self.stdout.write("Référentiel de compétences et pondération PrimeMatch restaurés.")
