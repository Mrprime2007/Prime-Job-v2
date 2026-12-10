from accounts.models import CandidateProfile, CompanyProfile, ProviderProfile, UserRole
from applications.models import Application
from moderation.models import Report
from opportunities.models import Opportunity
from services.models import ServiceOffering, ServiceRequest
from .llm_adapter import try_llm_json
from .primecareer import recommend_career_paths


def generate_role_advice(user, question: str = "") -> dict:
    """
    PrimeAssistant : conseiller IA adaptatif fournissant des conseils, diagnostics
    et orientations personnalisées selon le profil de l'utilisateur.
    """
    role = user.role if (user and user.is_authenticated) else "VISITEUR"
    clean_q = (question or "").strip()

    if role == UserRole.CANDIDAT:
        profile, _ = CandidateProfile.objects.get_or_create(user=user)
        skills = [s.name for s in profile.skills.all()]
        apps_count = Application.objects.filter(candidate=user).count()
        career = recommend_career_paths(profile, goal=clean_q)
        top_track = career["recommended_tracks"][0] if career["recommended_tracks"] else None

        tips = []
        if len(skills) < 4:
            tips.append("Ajoutez au moins 4 à 6 compétences clés dans votre profil pour augmenter votre score PrimeMatch (pondéré à 70 % sur les compétences).")
        if not profile.headline:
            tips.append("Renseignez un titre professionnel accrocheur (ex: « Développeur Python / Next.js ») pour attirer les recruteurs.")
        if not profile.cv_file:
            tips.append("Téléversez votre CV au format PDF afin de postuler en 1 clic.")
        if career["priority_skills_to_learn"]:
            tips.append(
                f"Compétences très demandées actuellement sur Prime Job à développer : {', '.join(career['priority_skills_to_learn'][:3])}."
            )
        if not tips:
            tips.append("Votre profil est solide ! Utilisez PrimeInterview pour simuler des entretiens sur vos postes cibles.")

        answer = (
            f"Bonjour {user.first_name or 'Candidat'} ! Vous avez actuellement {len(skills)} compétence(s) "
            f"enregistrée(s) et {apps_count} candidature(s) suivie(s). "
        )
        if top_track:
            answer += (
                f"Votre trajectoire la plus compatible est « {top_track['title']} » "
                f"({top_track['affinity_percent']} % d'affinité)."
            )
        if clean_q:
            llm_res = try_llm_json(
                "Tu es PrimeAssistant, conseiller carrière bienveillant sur Prime Job V2. Retourne un JSON {answer, tips, next_actions}.",
                f"Profil candidat: {skills}, {profile.years_of_experience} ans d'exp. Question: {clean_q}",
            )
            if llm_res and "answer" in llm_res:
                return {"role": role, **llm_res}

        return {
            "role": role,
            "answer": answer,
            "tips": tips,
            "orientation": top_track,
            "next_actions": [
                {"label": "Optimiser mon CV (PrimeCV)", "href": "/espace/candidat"},
                {"label": "Voir mes recommandations PrimeMatch", "href": "/espace/candidat"},
                {"label": "Explorer les offres près de moi", "href": "/opportunites"},
            ],
        }

    if role == UserRole.RECRUTEUR:
        company = CompanyProfile.objects.filter(owner=user).first()
        offers_count = Opportunity.objects.filter(created_by=user, status=Opportunity.Status.PUBLIEE).count()
        pending_apps = Application.objects.filter(
            opportunity__created_by=user, status=Application.Status.EN_ATTENTE
        ).count()

        tips = [
            "Précisez 4 à 6 compétences techniques exactes sur chaque offre : PrimeMatch classera automatiquement les meilleurs candidats en tête.",
            "Indiquez une fourchette salariale (ou gratification de stage en FCFA) et le mode de travail pour augmenter le taux de candidatures qualifiées.",
        ]
        if company and not company.is_verified:
            tips.append("Complétez la description et le site web de votre page entreprise pour obtenir le badge « Entreprise vérifiée ».")
        if pending_apps > 0:
            tips.append(f"Vous avez {pending_apps} candidature(s) en attente d'examen : répondez rapidement pour retenir les meilleurs profils.")

        return {
            "role": role,
            "answer": (
                f"Bonjour {user.first_name or 'Recruteur'} ({company.name if company else 'Entreprise'}). "
                f"Vous gérez {offers_count} offre(s) publiée(s) et {pending_apps} nouvelle(s) candidature(s) en attente."
            ),
            "tips": tips,
            "next_actions": [
                {"label": "Trier les candidatures par score PrimeMatch", "href": "/espace/recruteur"},
                {"label": "Publier une nouvelle offre ou stage", "href": "/espace/recruteur"},
            ],
        }

    if role == UserRole.PRESTATAIRE:
        provider = ProviderProfile.objects.filter(user=user).first()
        services_count = ServiceOffering.objects.filter(provider=provider, is_active=True).count() if provider else 0
        new_requests = ServiceRequest.objects.filter(
            service__provider__user=user, status=ServiceRequest.Status.NOUVELLE
        ).count()

        tips = [
            "Proposez au moins 2 prestations claires (ex: forfait livrable + tarif horaire en FCFA) avec des délais précis.",
            "Renseignez votre numéro WhatsApp et vos compétences clés pour rassurer les PME et clients locaux.",
        ]
        if new_requests > 0:
            tips.append(f"Vous avez {new_requests} nouvelle(s) demande(s) client(s) à accepter ou qualifier.")

        return {
            "role": role,
            "answer": (
                f"Bonjour {user.first_name or 'Prestataire'} ! Vous proposez {services_count} service(s) actif(s) "
                f"et avez {new_requests} demande(s) en attente."
            ),
            "tips": tips,
            "next_actions": [
                {"label": "Répondre aux demandes reçues", "href": "/espace/prestataire"},
                {"label": "Ajouter une nouvelle prestation", "href": "/espace/prestataire"},
            ],
        }

    if role == UserRole.ADMIN:
        open_reports = Report.objects.filter(status__in=[Report.Status.OUVERT, Report.Status.EN_COURS]).count()
        unverified_companies = CompanyProfile.objects.filter(is_verified=False).count()
        return {
            "role": role,
            "answer": (
                f"Tableau de supervision : {open_reports} signalement(s) ouvert(s) et "
                f"{unverified_companies} entreprise(s) en attente de vérification."
            ),
            "tips": [
                "Traitez prioritairement les signalements ouverts pour préserver la confiance sur la plateforme.",
                "Vérifiez les nouvelles entreprises inscrites avant de leur accorder le badge vérifié.",
            ],
            "next_actions": [
                {"label": "Ouvrir la console d'administration", "href": "/espace/admin"},
            ],
        }

    # Visiteur
    total_opps = Opportunity.objects.filter(status=Opportunity.Status.PUBLIEE).count()
    total_services = ServiceOffering.objects.filter(is_active=True).count()
    return {
        "role": "VISITEUR",
        "answer": (
            f"Bienvenue sur Prime Job V2 ! {total_opps} opportunités (emplois et stages) et "
            f"{total_services} services professionnels sont actuellement disponibles."
        ),
        "tips": [
            "Utilisez PrimeSearch en langage naturel (ex: « Stage en informatique à Yaoundé sans expérience »).",
            "Activez la géolocalisation « Autour de moi » pour découvrir les offres dans votre ville.",
            "Créez un compte Candidat, Recruteur ou Prestataire pour débloquer PrimeMatch, PrimeCV et le suivi en temps réel.",
        ],
        "next_actions": [
            {"label": "Explorer les offres & stages", "href": "/opportunites"},
            {"label": "Découvrir les prestataires", "href": "/services"},
            {"label": "Créer mon compte gratuit", "href": "/inscription"},
        ],
    }
