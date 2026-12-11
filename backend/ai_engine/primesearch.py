import re

from django.db.models import Q

from opportunities.models import Opportunity
from .primematch import normalize_token

KNOWN_CITIES = [
    "Yaoundé", "Douala", "Buea", "Bamenda", "Bafoussam", "Garoua",
    "Maroua", "Kribi", "Ngaoundéré", "Limbé", "Dakar", "Abidjan",
    "Libreville", "Kinshasa", "Lomé", "Cotonou", "Paris",
]

DOMAIN_KEYWORDS = {
    "informatique": ["informatique", "developpement", "logiciel", "python", "django", "react", "web", "data", "it", "dev"],
    "finance": ["finance", "comptabilite", "audit", "banque", "gestion"],
    "marketing": ["marketing", "communication", "digital", "commercial", "vente"],
    "ressources humaines": ["rh", "ressources humaines", "recrutement"],
    "design": ["design", "graphisme", "ui", "ux", "figma"],
    "ingenierie": ["genie", "ingenieur", "reseaux", "telecom", "btp"],
}

STOPWORDS = {
    "je", "cherche", "un", "une", "des", "de", "du", "en", "a", "au", "aux",
    "pour", "avec", "sans", "et", "ou", "le", "la", "les", "accessible",
    "etudiant", "etudiante", "poste", "offre", "opportunite", "travail",
}

# Libellés lisibles exposés au frontend (les clés techniques restent inchangées).
CRITERIA_LABELS = {
    "opportunity_type": "Type",
    "internship_type": "Stage",
    "contract_type": "Contrat",
    "experience_level": "Expérience",
    "work_mode": "Mode de travail",
    "location": "Lieu",
    "domain": "Domaine",
    "keywords": "Mots-clés",
}

VALUE_LABELS = {
    Opportunity.OpportunityType.STAGE: "Stage",
    Opportunity.OpportunityType.EMPLOI: "Emploi",
    Opportunity.InternshipType.ACADEMIQUE: "Stage académique",
    Opportunity.InternshipType.PROFESSIONNEL: "Stage professionnel",
    Opportunity.InternshipType.PREPROFESSIONNEL: "Stage préprofessionnel",
    Opportunity.ExperienceLevel.SANS_EXPERIENCE: "Sans expérience / débutant",
    Opportunity.ExperienceLevel.JUNIOR: "Junior (1–2 ans)",
    Opportunity.ExperienceLevel.INTERMEDIAIRE: "Intermédiaire (3–5 ans)",
    Opportunity.ExperienceLevel.SENIOR: "Senior (5+ ans)",
    Opportunity.WorkMode.PRESENTIEL: "Présentiel",
    Opportunity.WorkMode.HYBRIDE: "Hybride",
    Opportunity.WorkMode.TELETRAVAIL: "Télétravail",
    Opportunity.ContractType.CDI: "CDI",
    Opportunity.ContractType.CDD: "CDD",
    Opportunity.ContractType.FREELANCE: "Freelance",
    Opportunity.ContractType.TEMPS_PARTIEL: "Temps partiel",
}

DOMAIN_LABELS = {
    "informatique": "Informatique & Numérique",
    "finance": "Finance & Comptabilité",
    "marketing": "Marketing & Communication",
    "ressources humaines": "Ressources humaines",
    "design": "Design & Créatif",
    "ingenierie": "Ingénierie & Technique",
}


def parse_natural_query(query: str) -> dict:
    """
    PrimeSearch : extrait les critères structurés d'une requête en langage naturel.
    Exemple : « Je cherche un stage en informatique à Yaoundé, accessible à un étudiant sans expérience. »
    """
    raw = (query or "").strip()
    norm = normalize_token(raw)

    extracted = {
        "opportunity_type": None,
        "internship_type": None,
        "contract_type": None,
        "experience_level": None,
        "work_mode": None,
        "location": None,
        "domain": None,
        "keywords": [],
    }

    # Type d'opportunité
    if "stage" in norm or "internship" in norm:
        extracted["opportunity_type"] = Opportunity.OpportunityType.STAGE
        if "academique" in norm:
            extracted["internship_type"] = Opportunity.InternshipType.ACADEMIQUE
        elif "preprofessionnel" in norm or "pre-professionnel" in norm:
            extracted["internship_type"] = Opportunity.InternshipType.PREPROFESSIONNEL
        elif "professionnel" in norm:
            extracted["internship_type"] = Opportunity.InternshipType.PROFESSIONNEL
    elif any(k in norm for k in ("emploi", "job", "cdi", "cdd", "freelance", "poste")):
        extracted["opportunity_type"] = Opportunity.OpportunityType.EMPLOI

    # Contrat
    for contract in ("cdi", "cdd", "freelance"):
        if re.search(rf"\b{contract}\b", norm):
            extracted["contract_type"] = contract.upper()
            extracted["opportunity_type"] = Opportunity.OpportunityType.EMPLOI

    # Expérience
    if any(p in norm for p in ("sans experience", "debutant", "etudiant", "aucune experience", "0 an")):
        extracted["experience_level"] = Opportunity.ExperienceLevel.SANS_EXPERIENCE
    elif "junior" in norm:
        extracted["experience_level"] = Opportunity.ExperienceLevel.JUNIOR
    elif "intermediaire" in norm or "confirme" in norm:
        extracted["experience_level"] = Opportunity.ExperienceLevel.INTERMEDIAIRE
    elif "senior" in norm or "expert" in norm:
        extracted["experience_level"] = Opportunity.ExperienceLevel.SENIOR

    # Mode de travail
    if any(p in norm for p in ("teletravail", "remote", "a distance", "distance")):
        extracted["work_mode"] = Opportunity.WorkMode.TELETRAVAIL
    elif "hybride" in norm:
        extracted["work_mode"] = Opportunity.WorkMode.HYBRIDE
    elif "presentiel" in norm:
        extracted["work_mode"] = Opportunity.WorkMode.PRESENTIEL

    # Localisation
    for city in KNOWN_CITIES:
        if normalize_token(city) in norm:
            extracted["location"] = city
            break

    # Domaine
    for domain_label, triggers in DOMAIN_KEYWORDS.items():
        if any(re.search(rf"\b{re.escape(t)}\b", norm) for t in triggers):
            extracted["domain"] = domain_label
            break

    # Mots-clés résiduels significatifs
    tokens = re.findall(r"[a-z0-9\+\#\.]{2,}", norm)
    city_norm = normalize_token(extracted["location"] or "")
    ignored = STOPWORDS | {"stage", "emploi", "cdi", "cdd", "freelance", "experience", "junior", "senior", "remote", "teletravail"}
    if city_norm:
        ignored.add(city_norm)
    extracted["keywords"] = [t for t in dict.fromkeys(tokens) if t not in ignored][:6]

    return extracted


def describe_criteria(criteria: dict) -> list:
    """Transforme les critères techniques en pastilles lisibles pour l'interface."""
    chips = []
    for key, label in CRITERIA_LABELS.items():
        value = (criteria or {}).get(key)
        if isinstance(value, list):
            if not value:
                continue
            chips.append({"key": key, "label": label, "values": list(value)})
            continue
        if not value:
            continue
        display = VALUE_LABELS.get(value, value)
        if key == "domain":
            display = DOMAIN_LABELS.get(value, display)
        chips.append({"key": key, "label": label, "value": display})
    return chips


def _build_queryset(criteria: dict, skip: tuple = ()):
    """Construit le queryset en ignorant éventuellement certains critères (recherche élargie)."""
    qs = (
        Opportunity.objects.filter(status=Opportunity.Status.PUBLIEE)
        .select_related("company")
        .prefetch_related("required_skills")
    )

    if "opportunity_type" not in skip and criteria["opportunity_type"]:
        qs = qs.filter(opportunity_type=criteria["opportunity_type"])
    if "internship_type" not in skip and criteria["internship_type"]:
        qs = qs.filter(internship_type=criteria["internship_type"])
    if "contract_type" not in skip and criteria["contract_type"]:
        qs = qs.filter(contract_type=criteria["contract_type"])
    if "experience_level" not in skip and criteria["experience_level"]:
        qs = qs.filter(experience_level=criteria["experience_level"])
    if "work_mode" not in skip and criteria["work_mode"]:
        qs = qs.filter(work_mode=criteria["work_mode"])
    if "location" not in skip and criteria["location"]:
        qs = qs.filter(
            Q(location_city__icontains=criteria["location"])
            | Q(location_country__icontains=criteria["location"])
        )

    keyword_q = Q()
    search_terms = list(criteria["keywords"])
    if criteria["domain"] and criteria["domain"] not in search_terms:
        search_terms.append(criteria["domain"])

    if "keywords" not in skip and search_terms:
        for kw in search_terms:
            keyword_q |= (
                Q(title__icontains=kw)
                | Q(domain__icontains=kw)
                | Q(description__icontains=kw)
                | Q(required_skills__name__icontains=kw)
            )
        qs = qs.filter(keyword_q).distinct()

    return qs


def execute_prime_search(query: str):
    """Analyse la requête en langage naturel et retourne les critères extraits + le queryset correspondant."""
    criteria = parse_natural_query(query)
    return criteria, _build_queryset(criteria)


def relax_prime_search(criteria: dict):
    """Élargit progressivement la recherche quand aucun résultat exact n'existe.

    Retourne ``(queryset, removed_labels)`` : les critères retirés sont exposés à
    l'interface pour rester transparents sur la recherche appliquée.
    """
    attempts = [
        (("location",), ["Lieu"]),
        (("location", "keywords"), ["Lieu", "Mots-clés"]),
        (("location", "keywords", "work_mode", "contract_type"), ["Lieu", "Mots-clés", "Contrat", "Mode de travail"]),
        (("location", "keywords", "work_mode", "contract_type", "internship_type", "experience_level"), ["Lieu", "Mots-clés", "Contrat", "Mode de travail", "Niveau", "Type de stage"]),
    ]

    for skip, removed in attempts:
        qs = _build_queryset(criteria, skip=skip)
        if qs.exists():
            return qs, removed

    fallback = (
        Opportunity.objects.filter(status=Opportunity.Status.PUBLIEE)
        .select_related("company")
        .prefetch_related("required_skills")
    )
    return fallback, ["Tous les critères"]


def rank_results(opportunities: list, criteria: dict) -> list:
    """Classe les résultats par pertinence métier plutôt que par date seule."""
    keywords = [normalize_token(k) for k in (criteria or {}).get("keywords", []) if k]
    domain = normalize_token((criteria or {}).get("domain") or "")
    location = normalize_token((criteria or {}).get("location") or "")
    wanted_type = (criteria or {}).get("opportunity_type")

    def relevance(opportunity) -> tuple:
        title = normalize_token(opportunity.title)
        description = normalize_token(opportunity.description or "")
        opp_domain = normalize_token(opportunity.domain or "")
        score = 0
        for keyword in keywords:
            if keyword in title:
                score += 5
            elif keyword in opp_domain:
                score += 3
            elif keyword in description:
                score += 1
        if domain and domain in opp_domain:
            score += 4
        if location and location in normalize_token(opportunity.location_city or ""):
            score += 2
        if wanted_type and opportunity.opportunity_type == wanted_type:
            score += 2
        return (score, opportunity.published_at or opportunity.created_at)

    return sorted(opportunities, key=relevance, reverse=True)
