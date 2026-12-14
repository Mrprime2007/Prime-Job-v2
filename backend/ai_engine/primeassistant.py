"""PrimeAssistant — conseiller intelligent de Prime Job.

Le module fonctionne sans dépendance externe : un moteur d'intentions local
répond aux questions fréquentes en français (offres, CV, candidatures,
messagerie, services, administration...). Un fournisseur LLM optionnel
(OpenAI / Gemini) peut enrichir les réponses si une clé est configurée.
"""

import re
import unicodedata

from accounts.models import CandidateProfile, CompanyProfile, ProviderProfile, UserRole
from applications.models import Application
from moderation.models import Report
from opportunities.models import Opportunity
from services.models import ServiceOffering, ServiceRequest

from .knowledge import match_knowledge
from .llm_adapter import try_llm_json
from .primecareer import recommend_career_paths

# ---------------------------------------------------------------------------
# Normalisation et recherche locale dans le catalogue
# ---------------------------------------------------------------------------

_STOPWORDS = {
    "avec", "pour", "dans", "comment", "quel", "quelle", "quels", "quelles",
    "mon", "ma", "mes", "ton", "ta", "tes", "les", "des", "une", "aux",
    "est", "sont", "que", "qui", "quoi", "sur", "par", "pas", "plus",
    "vous", "nous", "elle", "ils", "elles", "etre", "avoir", "peux", "peut",
    "faire", "fait", "aide", "aider", "veux", "vouloir", "prime", "job",
    "bonjour", "salut", "merci", "svp", "please",
}


def _normalize(text: str) -> str:
    """Minuscule sans accents, pour comparer les questions librement."""
    text = unicodedata.normalize("NFKD", text or "")
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", text.lower()).strip()


def _has(question: str, *keywords: str) -> bool:
    """Vrai si un mot-clé (ou son radical) apparaît au début d'un mot."""
    return any(re.search(rf"\b{re.escape(k)}", question) for k in keywords)


def _search_catalog(question: str, limit: int = 3) -> list[str]:
    """Trouve les offres/services dont le texte correspond aux mots de la question."""
    tokens = [t for t in re.findall(r"[a-z0-9]{4,}", _normalize(question)) if t not in _STOPWORDS]
    if not tokens:
        return []

    scored: list[tuple[int, str]] = []

    opportunities = Opportunity.objects.filter(status=Opportunity.Status.PUBLIEE).values(
        "title", "domain", "description", "location_city", "opportunity_type", "company__name"
    )[:300]
    for row in opportunities:
        haystack = _normalize(
            " ".join(
                str(row.get(field) or "")
                for field in ("title", "domain", "description", "location_city")
            )
        )
        score = sum(1 for token in tokens if token in haystack)
        if score:
            kind = "Stage" if row["opportunity_type"] == Opportunity.OpportunityType.STAGE else "Emploi"
            scored.append(
                (
                    score,
                    f"{kind} — {row['title']} ({row['company__name']}, {row['location_city']})",
                )
            )

    services = ServiceOffering.objects.filter(is_active=True).values(
        "title", "domain", "description", "city"
    )[:300]
    for row in services:
        haystack = _normalize(
            " ".join(str(row.get(field) or "") for field in ("title", "domain", "description", "city"))
        )
        score = sum(1 for token in tokens if token in haystack)
        if score:
            scored.append((score, f"Service — {row['title']} ({row['city']})"))

    scored.sort(key=lambda item: item[0], reverse=True)

    results: list[str] = []
    seen: set[str] = set()
    for _, label in scored:
        if label in seen:
            continue
        seen.add(label)
        results.append(label)
        if len(results) >= limit:
            break
    return results


# ---------------------------------------------------------------------------
# Détection d'intention
# ---------------------------------------------------------------------------

_INTENTS: list[tuple[str, tuple[str, ...]]] = [
    ("interview", ("entretien", "interview", "primeinterview", "prepar")),
    ("cv", ("cv", "curriculum", "lettre de motivation", "primecv", "primelettre", "redig", "redaction")),
    ("apply", ("postul", "candidat", "envoyer ma", "envoyer mon", "appliqu", "dossier")),
    ("account", (
        "compte", "inscription", "inscri", "connect", "connexion", "mot de passe",
        "password", "identifiant", "s inscrire", "creer un compte",
    )),
    ("career", ("metier", "carriere", "orientation", "reconversion", "formation", "etude", "domaine")),
    ("match", ("match", "primematch", "score", "compatibil", "correspondance", "recommand", "pourcentage")),
    ("salary", ("salaire", "remuner", "tarif", "prix", "combien", "fcfa", "gratification", "honoraire", "gagner")),
    ("messaging", ("message", "messagerie", "whatsapp", "contact", "notification", "discut", "ecrire a")),
    ("location", ("autour de moi", "geolocal", "localis", "ville", "pres de", "proche", "ma region")),
    ("provider", ("prestataire", "prestation", "mes services", "devis", "demande de service", "freelanc")),
    ("recruiter", ("recrut", "publier", "candidats", "trier", "mon entreprise", "attirer")),
    ("admin", ("admin", "signalement", "moder", "verif", "gerer la plateforme")),
    ("coaching", (
        "objectif", "habitude", "routine", "prioris", "eisenhower", "pareto", "procrastin",
        "concentr", "focus", "productivite", "motiv", "confiance en moi", "confiance en soi",
        "estime", "emotion", "intelligence emotionnelle", "zone de confort", "echec",
        "stress", "anxiete", "epuisement", "burn out", "apprendre", "apprentissage",
        "communication", "storytelling", "negoci", "personal branding", "marque personnelle",
        "linkedin", "linkedln", "reseau professionnel",
        "marketing", "4p", "aida", "swot", "pestel", "positionnement", "proposition de valeur",
        "reseaux sociaux", "vendre", "vente", "prospection", "objection", "pricing", "fidelis",
        "management", "manager", "leadership", "equipe", "deleguer", "feedback",
        "entretien annuel", "recrutement", "gestion de projet", "jalon", "risque",
        "decision", "conflit", "changement", "budget", "epargne", "tresorerie",
        "developpement personnel", "se developper", "connaissance de soi", "mieux etre",
        "epanouissement", "amelioration personnelle", "travail sur soi", "vision de vie",
        "ikigai", "sens de la vie", "dire non", "limites", "mediter", "meditation",
        "pleine conscience", "respiration", "dormir", "sommeil", "repos", "relaxation",
        "fatigue", "gratitude", "optimisme", "rester positif", "pensee positive",
        "parler en public", "prise de parole", "l oral", "trac", "pitch",
        "livre", "livres", "lire", "lecture", "temps", "organisation",
        "covey", "kahneman", "dweck", "newport",
    )),
    ("search", ("cherche", "offre", "emploi", "stage", "job", "opportunit", "primesearch")),
    ("help", ("qui es", "que fais", "que peux", "comment ca marche", "fonctionnalit", "c est quoi", "aide", "aider", "besoin d aide")),
]


def _detect_intent(question: str) -> str:
    q = _normalize(question)
    if len(q) <= 30 and _has(q, "bonjour", "salut", "bonsoir", "hello", "coucou", "hey"):
        return "greeting"
    if len(q) <= 25 and _has(q, "merci", "thanks", "c est gentil"):
        return "thanks"
    for name, keywords in _INTENTS:
        if _has(q, *keywords):
            return name
    return "fallback"


def _assistant_llm(role: str, user, question: str, context: str = "") -> dict | None:
    """Essaie Gemini/LLM pour PrimeAssistant. Retourne None pour laisser le fallback local répondre."""
    name = (getattr(user, "first_name", "") or "").strip()
    llm_res = try_llm_json(
        "Tu es PrimeAssistant, l'assistant IA de Prime Job (plateforme emploi, stages, services professionnels au Cameroun/Afrique). "
        "Réponds en français, de façon claire, concrète, bienveillante et actionnable. "
        "Tu peux aider sur: emploi/stages, CV/lettres, entretiens, messagerie, services, développement personnel, marketing, management, contrats, orientation. "
        "Quand la question concerne Prime Job, donne des étapes précises dans la plateforme. "
        "Quand c'est une question générale, donne une réponse utile et structurée. "
        "Retourne uniquement un JSON avec les clés: answer (string), tips (liste de 2 a 4 conseils courts), next_actions (liste d'objets {label, href}). "
        "Les href doivent etre des chemins Prime Job valides parmi /opportunites, /services, /inscription, /connexion, /messages, /espace/candidat, /espace/recruteur, /espace/prestataire, /espace/admin, /assistant.",
        f"Role utilisateur: {role}. Nom: {name or 'utilisateur'}. Contexte: {context}\nQuestion: {question}",
    )
    if not (llm_res and isinstance(llm_res.get("answer"), str) and llm_res["answer"].strip()):
        return None

    out: dict = {"answer": llm_res["answer"].strip()}
    tips = llm_res.get("tips")
    if isinstance(tips, list):
        cleaned_tips = [str(t).strip() for t in tips if str(t).strip()]
        if cleaned_tips:
            out["tips"] = cleaned_tips[:5]
    actions = llm_res.get("next_actions")
    if isinstance(actions, list):
        cleaned_actions = []
        for action in actions:
            if isinstance(action, dict) and action.get("label") and action.get("href"):
                cleaned_actions.append(
                    {"label": str(action["label"]).strip(), "href": str(action["href"]).strip()}
                )
        if cleaned_actions:
            out["next_actions"] = cleaned_actions[:4]
    return out


def _default_actions(role: str) -> list[dict]:
    if role == UserRole.CANDIDAT:
        return [
            {"label": "Ouvrir mon espace candidat", "href": "/espace/candidat"},
            {"label": "Explorer les offres & stages", "href": "/opportunites"},
            {"label": "Voir mes messages", "href": "/messages"},
        ]
    if role == UserRole.RECRUTEUR:
        return [
            {"label": "Ouvrir mon espace recruteur", "href": "/espace/recruteur"},
            {"label": "Voir les offres publiées", "href": "/opportunites"},
            {"label": "Messagerie", "href": "/messages"},
        ]
    if role == UserRole.PRESTATAIRE:
        return [
            {"label": "Ouvrir mon espace prestataire", "href": "/espace/prestataire"},
            {"label": "Découvrir les services", "href": "/services"},
            {"label": "Messagerie", "href": "/messages"},
        ]
    if role == UserRole.ADMIN:
        return [
            {"label": "Ouvrir la console d'administration", "href": "/espace/admin"},
            {"label": "Voir les offres & stages", "href": "/opportunites"},
        ]
    return [
        {"label": "Explorer les offres & stages", "href": "/opportunites"},
        {"label": "Découvrir les prestataires", "href": "/services"},
        {"label": "Créer mon compte gratuit", "href": "/inscription"},
    ]


def _local_answer(
    role: str,
    user,
    question: str,
    *,
    top_track: dict | None = None,
    personal_tips: list[str] | None = None,
) -> dict:
    """Répond à une question libre, sans dépendre d'un service LLM externe."""
    intent = _detect_intent(question)
    name = (getattr(user, "first_name", "") or "").strip()
    hello = f" {name}" if name else ""
    actions = _default_actions(role)
    matches = _search_catalog(question)

    if intent == "greeting":
        return {
            "answer": (
                f"Bonjour{hello} ! Je suis PrimeAssistant, votre conseiller Prime Job. "
                "Posez-moi une question sur les offres, votre CV, vos candidatures, la messagerie "
                "ou vos services : je vous réponds avec des étapes concrètes."
            ),
            "tips": [
                "Exemples de questions : « Comment postuler à une offre ? », « Comment améliorer mon CV ? », « Comment fixer mes tarifs ? ».",
            ],
            "next_actions": actions,
        }

    if intent == "thanks":
        return {
            "answer": f"Avec plaisir{hello} ! Si vous voulez aller plus loin, je peux vous guider sur une offre précise, votre CV ou vos candidatures.",
            "tips": ["Dites-moi simplement ce que vous voulez accomplir maintenant."],
            "next_actions": actions,
        }

    if intent == "help":
        return {
            "answer": (
                "PrimeAssistant vous guide sur toute la plateforme : recherche d'emplois et de stages "
                "(PrimeSearch), CV et lettres (PrimeCV / PrimeLettre), score de compatibilité (PrimeMatch), "
                "préparation d'entretien (PrimeInterview), candidatures, messagerie et services professionnels."
            ),
            "tips": [
                "Candidat : postuler, suivre ses candidatures, générer un CV ou une lettre en français/anglais.",
                "Recruteur : publier une offre, trier les candidats par PrimeMatch et échanger avec eux.",
                "Prestataire : présenter ses prestations, fixer ses tarifs en FCFA et répondre aux demandes.",
            ],
            "next_actions": actions,
        }

    if intent == "coaching":
        knowledge = match_knowledge(question, role)
        if knowledge:
            next_actions = (
                [
                    {"label": "Ouvrir mon espace candidat", "href": "/espace/candidat"},
                    {"label": "Voir les offres & stages", "href": "/opportunites"},
                ]
                if role == UserRole.CANDIDAT
                else actions
            )
            return {
                "answer": knowledge["answer"],
                "tips": knowledge["tips"],
                "next_actions": next_actions,
            }

    if intent == "interview":
        return {
            "answer": (
                "PrimeInterview vous entraîne avec des questions types par métier, un minuteur et un retour "
                "sur vos réponses. Préparez 3 exemples concrets (situation, action, résultat) et indiquez le "
                "poste visé pour un entraînement ciblé."
            ),
            "tips": [
                "Structurez chaque réponse : contexte, action que vous avez menée, résultat mesurable.",
                "Préparez aussi 2 questions à poser au recruteur sur l'équipe et les missions.",
                "Entraînez-vous à voix haute : 1 à 2 minutes par réponse suffisent.",
            ],
            "next_actions": [
                {"label": "M'entraîner avec PrimeInterview", "href": "/espace/candidat"},
                {"label": "Voir les offres & stages", "href": "/opportunites"},
            ],
        }

    if intent == "cv":
        if role == UserRole.CANDIDAT:
            answer = (
                "Ouvrez votre espace candidat → onglet « Outils IA (CV & Lettre) ». PrimeCV construit un CV "
                "propre à partir de votre profil, avec le type de CV adapté (anti-chronologique, "
                "chronologique, par compétences, mixte, débutant ou vidéo) et un modèle visuel au choix "
                "(moderne, classique, professionnel, minimaliste, créatif, artistique, ATS). Export PDF, "
                "texte ou HTML, et PrimeLettre rédige une lettre ciblée en français ou en anglais."
            )
            next_actions = [
                {"label": "Générer mon CV (PrimeCV)", "href": "/espace/candidat"},
                {"label": "Rédiger une lettre (PrimeLettre)", "href": "/espace/candidat"},
                {"label": "Voir les offres & stages", "href": "/opportunites"},
            ]
        else:
            answer = (
                "PrimeCV et PrimeLettre sont les outils de création de CV et de lettre de motivation pour les "
                "comptes Candidat. Un recruteur peut demander un CV PDF directement depuis une candidature ; "
                "un prestataire présente ses réalisations sur sa fiche de service."
            )
            next_actions = actions
        return {
            "answer": answer,
            "tips": [
                "Complétez d'abord compétences, expériences et formations : PrimeCV les réutilise automatiquement.",
                "Choisissez le type de CV selon votre parcours : débutant si peu d'expérience, par compétences si votre parcours est atypique.",
                "Téléversez votre CV au format PDF pour postuler en un clic.",
                "Adaptez la lettre à l'offre : nom de l'entreprise, poste exact et 1 à 2 réalisations concrètes.",
            ],
            "next_actions": next_actions,
        }

    if intent == "apply":
        if role == UserRole.CANDIDAT:
            apply_actions = [
                {"label": "Voir les offres & stages", "href": "/opportunites"},
                {"label": "Ouvrir mon espace candidat", "href": "/espace/candidat"},
                {"label": "Compléter mon profil / CV", "href": "/espace/candidat"},
            ]
        elif role == "VISITEUR":
            apply_actions = [
                {"label": "Voir les offres & stages", "href": "/opportunites"},
                {"label": "Créer mon compte gratuit", "href": "/inscription"},
                {"label": "Me connecter", "href": "/connexion"},
            ]
        else:
            apply_actions = actions
        return {
            "answer": (
                "Pour postuler : ouvrez une offre dans « Offres & Stages », cliquez sur « Postuler », vérifiez "
                "votre CV et vos coordonnées, puis envoyez. Si votre CV PDF est déjà dans votre profil, la "
                "candidature part en un clic."
            ),
            "tips": [
                "Ajoutez un message court et personnalisé : pourquoi ce poste et ce que vous apportez.",
                "Vérifiez les prérequis (compétences, expérience, ville) avant d'envoyer.",
                "Suivez ensuite l'état de vos candidatures dans votre espace candidat.",
            ],
            "next_actions": apply_actions,
        }

    if intent == "account":
        return {
            "answer": (
                "Créez un compte gratuit en quelques secondes : cliquez sur « Créer un compte », choisissez "
                "votre profil (Candidat, Recruteur ou Prestataire), puis validez votre email. Pour vous "
                "connecter, utilisez « Connexion » avec votre email et votre mot de passe. En cas d'oubli, "
                "le lien « Mot de passe oublié » envoie un email de réinitialisation."
            ),
            "tips": [
                "Choisissez le bon rôle : Candidat pour postuler, Recruteur pour publier des offres, Prestataire pour vendre des services.",
                "Utilisez une adresse email valide : elle sert aux notifications et à la réinitialisation.",
                "Choisissez un mot de passe long et unique, jamais réutilisé sur un autre site.",
            ],
            "next_actions": [
                {"label": "Créer mon compte gratuit", "href": "/inscription"},
                {"label": "Me connecter", "href": "/connexion"},
                {"label": "Explorer les offres", "href": "/opportunites"},
            ],
        }

    if intent == "career":
        if role == UserRole.CANDIDAT and top_track:
            answer = (
                f"D'après votre profil, la trajectoire la plus compatible est « {top_track['title']} » "
                f"({top_track['affinity_percent']} % d'affinité). Pour affiner l'orientation, indiquez votre "
                "métier cible ou les compétences que vous souhaitez développer."
            )
        else:
            answer = (
                "Prime Job couvre de nombreux métiers (informatique, gestion, marketing, santé, artisanat, "
                "services...). Créez un profil candidat avec vos compétences pour obtenir une orientation "
                "personnalisée via PrimeMatch et PrimeCareer."
            )
        return {
            "answer": answer,
            "tips": [
                "Listez 4 à 6 compétences que vous maîtrisez réellement : elles pèsent le plus dans le score.",
                "Regardez les offres les plus fréquentes dans votre domaine pour cibler les compétences à renforcer.",
                "Testez deux ou trois pistes avant de vous spécialiser : stages, missions courtes, projets personnels.",
            ],
            "next_actions": [
                {"label": "Voir les offres & stages", "href": "/opportunites"},
                {"label": "Ouvrir mon espace candidat", "href": "/espace/candidat"},
            ] if role == UserRole.CANDIDAT else actions,
        }

    if intent == "match":
        if role == UserRole.RECRUTEUR:
            answer = (
                "PrimeMatch classe automatiquement les candidats selon leur compatibilité avec votre offre : "
                "compétences requises, expérience, ville et contrat. Plus votre offre précise 4 à 6 compétences "
                "exactes, plus le classement est pertinent."
            )
            next_actions = [
                {"label": "Trier les candidatures", "href": "/espace/recruteur"},
                {"label": "Publier une offre", "href": "/espace/recruteur"},
            ]
        else:
            answer = (
                "PrimeMatch calcule un score de compatibilité entre votre profil et chaque offre : "
                "compétences (~70 %), expérience, ville et type de contrat. Plus votre profil est complet, "
                "plus le score est fiable."
            )
            next_actions = [
                {"label": "Voir mes recommandations", "href": "/espace/candidat"},
                {"label": "Compléter mes compétences", "href": "/espace/candidat"},
                {"label": "Voir les offres", "href": "/opportunites"},
            ]
        return {
            "answer": answer,
            "tips": [
                "Utilisez le même vocabulaire que les offres pour vos compétences (ex. « Django », « Next.js »).",
                "Renseignez votre niveau d'expérience et vos villes préférées.",
                "Ciblez en priorité les offres où votre score dépasse 70 %.",
            ],
            "next_actions": next_actions,
        }

    if intent == "salary":
        if _has(_normalize(question), "negoci"):
            knowledge = match_knowledge(question, role)
            if knowledge:
                return {
                    "answer": knowledge["answer"],
                    "tips": knowledge["tips"],
                    "next_actions": actions,
                }
        if role == UserRole.PRESTATAIRE:
            answer = (
                "Sur Prime Job, affichez un tarif clair en FCFA : forfait pour un livrable précis, tarif "
                "horaire pour un accompagnement, ou sur devis pour un projet complexe. Indiquez ce qui est "
                "inclus et les délais pour rassurer les clients."
            )
            next_actions = [
                {"label": "Gérer mes prestations", "href": "/espace/prestataire"},
                {"label": "Voir les services", "href": "/services"},
            ]
        elif role == UserRole.RECRUTEUR:
            answer = (
                "Indiquez une fourchette réaliste en FCFA sur chaque offre (ou une gratification pour un "
                "stage). Une fourchette transparente attire des candidatures mieux ciblées et réduit les "
                "échanges inutiles."
            )
            next_actions = [
                {"label": "Modifier mes offres", "href": "/espace/recruteur"},
                {"label": "Voir les offres publiées", "href": "/opportunites"},
            ]
        else:
            answer = (
                "Les offres affichent une fourchette en FCFA lorsqu'elle est disponible ; les stages peuvent "
                "préciser une gratification. Comparez la fourchette, le type de contrat et le mode de travail "
                "(présentiel, hybride, télétravail) avant de postuler."
            )
            next_actions = [
                {"label": "Voir les offres & stages", "href": "/opportunites"},
                {"label": "Voir les services", "href": "/services"},
            ]
        return {
            "answer": answer,
            "tips": [
                "Un tarif ou un salaire annoncé en FCFA évite les malentendus dès le premier échange.",
                "Précisez si le montant est mensuel, journalier, horaire ou forfaitaire.",
                "Négociez toujours le périmètre avant le prix : livrables, délais et conditions de paiement.",
            ],
            "next_actions": next_actions,
        }

    if intent == "messaging":
        return {
            "answer": (
                "La messagerie Prime Job relie candidats, entreprises et prestataires. Ouvrez « Messagerie », "
                "choisissez une conversation ou contactez une entreprise depuis une offre. Les numéros "
                "WhatsApp partagés deviennent automatiquement cliquables et vous recevez des notifications."
            ),
            "tips": [
                "Ne partagez jamais mot de passe ou pièce d'identité dans un premier message.",
                "Sur mobile, le bouton WhatsApp ouvre directement l'application.",
                "Consultez vos notifications pour ne pas manquer une réponse.",
            ],
            "next_actions": [
                {"label": "Ouvrir la messagerie", "href": "/messages"},
                {"label": "Voir les offres & stages", "href": "/opportunites"},
            ],
        }

    if intent == "location":
        return {
            "answer": (
                "Activez « Autour de moi » sur la page Offres & Stages : avec votre accord, Prime Job utilise "
                "votre position pour trier les offres par distance. Vous pouvez aussi filtrer par ville ou "
                "rechercher par exemple « stage à Douala » dans PrimeSearch."
            ),
            "tips": [
                "Autorisez la géolocalisation dans votre navigateur pour de meilleurs résultats.",
                "Sans GPS, saisissez simplement votre ville dans le champ de recherche.",
                "Comparez aussi le mode de travail : certaines offres sont en télétravail.",
            ],
            "next_actions": actions,
        }

    if intent == "provider":
        if role == UserRole.PRESTATAIRE:
            answer = (
                "Pour recevoir plus de demandes : publiez 2 à 3 prestations précises avec livrables, délais et "
                "tarifs en FCFA, ajoutez des exemples de réalisations et répondez rapidement aux demandes."
            )
            next_actions = [
                {"label": "Gérer mes prestations", "href": "/espace/prestataire"},
                {"label": "Voir les demandes reçues", "href": "/espace/prestataire"},
            ]
        else:
            answer = (
                "La page « Prestataires » regroupe les professionnels par domaine et par ville. Ouvrez une "
                "fiche pour voir les tarifs et les réalisations, puis envoyez une demande directement depuis "
                "la prestation qui vous intéresse."
            )
            next_actions = [
                {"label": "Découvrir les prestataires", "href": "/services"},
                {"label": "Voir les offres & stages", "href": "/opportunites"},
            ]
        return {
            "answer": answer,
            "tips": [
                "Décrivez un livrable concret plutôt qu'un service vague : le client comprend mieux la valeur.",
                "Affichez vos délais et conditions de paiement dès la fiche de service.",
                "Un numéro WhatsApp cliquable accélère la prise de contact.",
            ],
            "next_actions": next_actions,
        }

    if intent == "recruiter":
        return {
            "answer": (
                "Pour recruter efficacement : publiez une offre avec 4 à 6 compétences précises, une fourchette "
                "salariale en FCFA et le mode de travail. PrimeMatch classe alors les candidats par "
                "compatibilité ; triez, ouvrez les profils et répondez depuis votre espace recruteur."
            ),
            "tips": [
                "Décrivez les missions réelles : les candidats postulent davantage quand le poste est clair.",
                "Répondez rapidement aux candidatures : les meilleurs profils sont souvent sollicités ailleurs.",
                "Utilisez la messagerie pour qualifier un candidat avant l'entretien.",
            ],
            "next_actions": [
                {"label": "Ouvrir mon espace recruteur", "href": "/espace/recruteur"},
                {"label": "Publier une offre", "href": "/espace/recruteur"},
                {"label": "Trier les candidatures", "href": "/espace/recruteur"},
            ],
        }

    if intent == "admin":
        return {
            "answer": (
                "La console d'administration permet de superviser la plateforme : signalements, vérification "
                "des entreprises, statistiques des offres et des services. Traitez en priorité les signalements "
                "ouverts pour préserver la confiance des utilisateurs."
            ),
            "tips": [
                "Vérifiez une entreprise avant de lui accorder le badge « vérifiée ».",
                "Traitez les signalements ouverts dans les 24 à 48 h.",
                "Surveillez les offres suspectes ou incomplètes.",
            ],
            "next_actions": [
                {"label": "Ouvrir la console d'administration", "href": "/espace/admin"},
                {"label": "Voir les offres & stages", "href": "/opportunites"},
            ],
        }

    if intent == "search":
        if matches:
            answer = (
                "Voici ce que j'ai trouvé sur Prime Job pour votre recherche : "
                + " • ".join(matches)
                + ". Ouvrez « Offres & Stages » ou « Prestataires » pour voir les détails et postuler."
            )
        else:
            answer = (
                "Utilisez PrimeSearch en langage naturel (ex. « stage en informatique à Douala sans "
                "expérience ») ou les filtres de la page Offres & Stages : type d'opportunité, ville, "
                "contrat et mode de travail."
            )
        return {
            "answer": answer,
            "tips": [
                "Précisez le métier, la ville et le niveau d'expérience pour affiner les résultats.",
                "Sauvegardez les offres intéressantes et relisez les prérequis avant de postuler.",
                "Explorez aussi les services si vous cherchez un prestataire plutôt qu'un emploi.",
            ],
            "next_actions": [
                {"label": "Voir les offres & stages", "href": "/opportunites"},
                {"label": "Découvrir les prestataires", "href": "/services"},
            ],
        }

    # Fallback : question libre non reconnue → reste utile et contextuel.
    knowledge = match_knowledge(question, role)
    if knowledge:
        return {
            "answer": knowledge["answer"],
            "tips": knowledge["tips"],
            "next_actions": actions,
        }

    if matches:
        answer = (
            f"Pour « {question.strip()} », voici les résultats les plus proches sur Prime Job : "
            + " • ".join(matches)
            + ". Ouvrez une offre ou un service pour voir les détails."
        )
    else:
        answer = (
            f"Bonne question{hello} ! Je n'ai pas de réponse préprogrammée exacte pour « {question.strip()} », "
            "mais je peux vous guider sur Prime Job : recherche d'offres et de stages, CV et lettres, "
            "candidatures, messagerie, services et administration."
        )

    tips = list(personal_tips or [])
    tips.append(
        "Reformulez si besoin avec un mot-clé précis : postuler, CV, entretien, salaire, messagerie, prestataire..."
    )
    return {"answer": answer, "tips": tips[:4], "next_actions": actions}


# ---------------------------------------------------------------------------
# Point d'entrée
# ---------------------------------------------------------------------------


def generate_role_advice(user, question: str = "") -> dict:
    """
    PrimeAssistant : conseiller adaptatif fournissant des conseils, diagnostics
    et réponses personnalisées selon le profil de l'utilisateur.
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

        if clean_q:
            llm_res = _assistant_llm(
                role,
                user,
                clean_q,
                context=(
                    f"Candidat: competences={skills}, experience={profile.years_of_experience} ans, "
                    f"candidatures={apps_count}, orientation={top_track.get('title') if top_track else 'aucune'}."
                ),
            )
            if llm_res:
                return {"role": role, "orientation": top_track, **llm_res}
            local = _local_answer(
                role, user, clean_q, top_track=top_track, personal_tips=tips
            )
            return {"role": role, "orientation": top_track, **local}

        answer = (
            f"Bonjour {user.first_name or 'Candidat'} ! Vous avez actuellement {len(skills)} compétence(s) "
            f"enregistrée(s) et {apps_count} candidature(s) suivie(s). "
        )
        if top_track:
            answer += (
                f"Votre trajectoire la plus compatible est « {top_track['title']} » "
                f"({top_track['affinity_percent']} % d'affinité)."
            )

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

        if clean_q:
            llm_res = _assistant_llm(role, user, clean_q, context=f"Conseils contexte metier: {tips}")
            if llm_res:
                return {"role": role, **llm_res}
            local = _local_answer(role, user, clean_q, personal_tips=tips)
            return {"role": role, **local}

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

        if clean_q:
            llm_res = _assistant_llm(role, user, clean_q, context=f"Conseils contexte metier: {tips}")
            if llm_res:
                return {"role": role, **llm_res}
            local = _local_answer(role, user, clean_q, personal_tips=tips)
            return {"role": role, **local}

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
        tips = [
            "Traitez prioritairement les signalements ouverts pour préserver la confiance sur la plateforme.",
            "Vérifiez les nouvelles entreprises inscrites avant de leur accorder le badge vérifié.",
        ]

        if clean_q:
            llm_res = _assistant_llm(role, user, clean_q, context=f"Conseils contexte metier: {tips}")
            if llm_res:
                return {"role": role, **llm_res}
            local = _local_answer(role, user, clean_q, personal_tips=tips)
            return {"role": role, **local}

        return {
            "role": role,
            "answer": (
                f"Tableau de supervision : {open_reports} signalement(s) ouvert(s) et "
                f"{unverified_companies} entreprise(s) en attente de vérification."
            ),
            "tips": tips,
            "next_actions": [
                {"label": "Ouvrir la console d'administration", "href": "/espace/admin"},
            ],
        }

    # Visiteur
    total_opps = Opportunity.objects.filter(status=Opportunity.Status.PUBLIEE).count()
    total_services = ServiceOffering.objects.filter(is_active=True).count()

    if clean_q:
        llm_res = _assistant_llm(
            "VISITEUR",
            user,
            clean_q,
            context=f"Visiteur. Opportunites publiees={total_opps}, services actifs={total_services}.",
        )
        if llm_res:
            return {"role": "VISITEUR", **llm_res}
        local = _local_answer(
            "VISITEUR",
            user,
            clean_q,
            personal_tips=[
                "Créez un compte Candidat, Recruteur ou Prestataire pour débloquer PrimeMatch, PrimeCV et le suivi en temps réel.",
            ],
        )
        return {"role": "VISITEUR", **local}

    return {
        "role": "VISITEUR",
        "answer": (
            f"Bienvenue sur Prime Job ! {total_opps} opportunités (emplois et stages) et "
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
