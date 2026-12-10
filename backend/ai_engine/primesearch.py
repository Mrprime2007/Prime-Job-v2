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


def execute_prime_search(query: str):
    """Analyse la requête en langage naturel et retourne les critères extraits + le queryset correspondant."""
    criteria = parse_natural_query(query)
    qs = Opportunity.objects.filter(status=Opportunity.Status.PUBLIEE).select_related("company").prefetch_related("required_skills")

    if criteria["opportunity_type"]:
        qs = qs.filter(opportunity_type=criteria["opportunity_type"])
    if criteria["internship_type"]:
        qs = qs.filter(internship_type=criteria["internship_type"])
    if criteria["contract_type"]:
        qs = qs.filter(contract_type=criteria["contract_type"])
    if criteria["experience_level"]:
        qs = qs.filter(experience_level=criteria["experience_level"])
    if criteria["work_mode"]:
        qs = qs.filter(work_mode=criteria["work_mode"])
    if criteria["location"]:
        qs = qs.filter(
            Q(location_city__icontains=criteria["location"])
            | Q(location_country__icontains=criteria["location"])
        )

    keyword_q = Q()
    search_terms = list(criteria["keywords"])
    if criteria["domain"] and criteria["domain"] not in search_terms:
        search_terms.append(criteria["domain"])

    for kw in search_terms:
        keyword_q |= (
            Q(title__icontains=kw)
            | Q(domain__icontains=kw)
            | Q(description__icontains=kw)
            | Q(required_skills__name__icontains=kw)
        )
    if search_terms:
        qs = qs.filter(keyword_q).distinct()

    return criteria, qs
