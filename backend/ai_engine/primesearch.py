"""PrimeSearch — recherche en langage naturel sur les offres et stages.

La recherche combine trois niveaux :

1. **Compréhension** : extraction du type (emploi/stage), du contrat, du niveau
   d'expérience, du mode de travail, de la ville, du domaine et des mots-clés.
2. **Rappel** : requête large (OU) sur le titre, le domaine, la description et
   les compétences, avec synonymes métier et exclusions explicites.
3. **Précision** : classement par pertinence (titre > compétences > domaine >
   description), avec bonus de fraîcheur et de correspondance de critères.

Les requêtes acceptent aussi les guillemets pour une expression exacte et le
signe « - » (ou NOT / SAUF) pour exclure un mot.
"""

import re

from django.db.models import Q
from django.utils import timezone

from opportunities.models import Opportunity
from .llm_adapter import try_llm_json
from .primematch import SKILL_SYNONYMS, canonical_skill, normalize_token

# Villes reconnues et graphies sans accent.
KNOWN_CITIES = [
    "Yaoundé", "Douala", "Buea", "Bamenda", "Bafoussam", "Garoua",
    "Maroua", "Kribi", "Ngaoundéré", "Limbé", "Dakar", "Abidjan",
    "Libreville", "Kinshasa", "Lomé", "Cotonou", "Paris", "Lyon",
    "Marseille", "Bruxelles", "Montréal", "Genève", "Brazzaville",
    "Bangui", "Ndjamena", "Malabo", "Bata", "Bertoua", "Ebolowa",
]

CITY_ALIASES = {normalize_token(city): city for city in KNOWN_CITIES}
CITY_ALIASES.update(
    {
        "yaounde": "Yaoundé",
        "douala": "Douala",
        "buea": "Buea",
        "bamenda": "Bamenda",
        "bafoussam": "Bafoussam",
        "ngaoundere": "Ngaoundéré",
        "limbe": "Limbé",
        "lome": "Lomé",
        "cotonou": "Cotonou",
        "montreal": "Montréal",
        "geneve": "Genève",
        "ndjamena": "Ndjamena",
    }
)

DOMAIN_KEYWORDS = {
    "informatique": [
        "informatique", "developpement", "logiciel", "python", "django", "react",
        "web", "data", "it", "dev", "fullstack", "full stack", "frontend",
        "backend", "mobile", "cybersecurite", "cloud", "devops",
    ],
    "finance": [
        "finance", "comptabilite", "audit", "banque", "gestion", "fiscalite",
        "tresorerie", "controle de gestion", "paie", "assurance",
    ],
    "marketing": [
        "marketing", "communication", "digital", "commercial", "vente",
        "reseaux sociaux", "seo", "publicite", "community", "branding",
    ],
    "ressources humaines": [
        "rh", "ressources humaines", "recrutement", "talent", "formation",
        "sirh", "gestion du personnel",
    ],
    "design": [
        "design", "graphisme", "ui", "ux", "figma", "photoshop", "illustration",
        "direction artistique", "motion design",
    ],
    "ingenierie": [
        "genie", "ingenieur", "reseaux", "telecom", "btp", "mecanique",
        "electrique", "civil", "maintenance", "industrie",
    ],
    "sante": [
        "sante", "infirmier", "infirmiere", "medecin", "pharmacie", "aide soignant",
        "sage femme", "laboratoire", "clinique", "hopital",
    ],
    "education": [
        "education", "enseignement", "enseignant", "professeur", "formateur",
        "ecole", "universite", "pedagogie",
    ],
    "logistique": [
        "logistique", "transport", "supply chain", "achat", "approvisionnement",
        "magasin", "entrepot", "douane",
    ],
    "droit": [
        "droit", "juridique", "avocat", "notaire", "conformite", "contrats",
        "contentieux",
    ],
    "hotellerie": [
        "hotellerie", "restauration", "tourisme", "cuisine", "serveur",
        "receptionniste", "hotel",
    ],
    "agriculture": [
        "agriculture", "agronomie", "elevage", "peche", "agroalimentaire",
        "planteur", "foresterie",
    ],
}

STOPWORDS = {
    "je", "cherche", "un", "une", "des", "de", "du", "en", "a", "au", "aux",
    "pour", "avec", "sans", "et", "ou", "le", "la", "les", "accessible",
    "etudiant", "etudiante", "poste", "offre", "opportunite", "travail",
    "recherche", "souhaite", "voudrais", "aimerais", "dans", "sur", "par",
    "mon", "ma", "mes", "qui", "que", "quoi", "comment", "plus", "tres",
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
    "salary_min": "Salaire minimum",
    "keywords": "Mots-clés",
    "phrases": "Expression",
    "exclude_keywords": "À exclure",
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
    "sante": "Santé & Bien-être",
    "education": "Éducation & Formation",
    "logistique": "Logistique & Transport",
    "droit": "Droit & Juridique",
    "hotellerie": "Hôtellerie & Tourisme",
    "agriculture": "Agriculture & Agroalimentaire",
}


def _alias_city(value: str) -> str | None:
    return CITY_ALIASES.get(normalize_token(value))


def _extract_exclusions(norm: str) -> tuple[list[str], str]:
    """Retire les termes exclus (``-mot``, ``NOT mot``, ``sauf mot``)."""
    excluded: list[str] = []
    working = norm

    for pattern in (r"\bsauf\s+([a-z0-9+#\.]+)", r"\bnot\s+([a-z0-9+#\.]+)", r"\bexclure\s+([a-z0-9+#\.]+)"):
        for match in re.findall(pattern, working):
            excluded.append(match)
        working = re.sub(pattern, " ", working)

    for match in re.findall(r"(?:^|\s)-([a-z0-9+#\.]{2,})", working):
        excluded.append(match)
    working = re.sub(r"(?:^|\s)-[a-z0-9+#\.]{2,}", " ", working)

    return list(dict.fromkeys(excluded)), working


def _extract_salary_min(text: str) -> int | None:
    """Repère un salaire minimum exprimé en FCFA (« 300k », « 250 000 FCFA »)."""
    lower = (text or "").lower()
    match = re.search(r"\b(\d{1,3})\s*k\b", lower)
    if match:
        return int(match.group(1)) * 1000
    match = re.search(r"\b(\d{1,3})\s*mille\b", lower)
    if match:
        return int(match.group(1)) * 1000

    has_currency = any(token in lower for token in ("fcfa", "xaf", "franc", "cfa"))
    has_salary_word = any(
        token in lower
        for token in ("salaire", "paye", "remuneration", "gagne", "minimum", "au moins")
    )
    for candidate in re.findall(r"\d[\d\s\.]{2,12}", lower):
        digits = re.sub(r"[\s\.]", "", candidate)
        if not digits.isdigit():
            continue
        value = int(digits)
        if value >= 10000 and (has_currency or has_salary_word):
            return value
    return None


def parse_natural_query(query: str) -> dict:
    """
    PrimeSearch : extrait les critères structurés d'une requête en langage naturel.
    Exemple : « Je cherche un stage en informatique à Yaoundé, accessible à un étudiant sans expérience. »
    """
    raw = (query or "").strip()

    # Expressions entre guillemets = recherche exacte.
    phrases = [p.strip() for p in re.findall(r'"([^"]+)"', raw) if p.strip()]
    raw_without_phrases = re.sub(r'"[^"]+"', " ", raw)

    norm = normalize_token(raw_without_phrases)
    excluded, norm = _extract_exclusions(norm)

    extracted = {
        "opportunity_type": None,
        "internship_type": None,
        "contract_type": None,
        "experience_level": None,
        "work_mode": None,
        "location": None,
        "domain": None,
        "salary_min": None,
        "keywords": [],
        "phrases": phrases,
        "exclude_keywords": excluded,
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

    # Localisation : villes connues, puis alias sans accent.
    for city in KNOWN_CITIES:
        if normalize_token(city) in norm:
            extracted["location"] = city
            break
    if not extracted["location"]:
        for alias, city in CITY_ALIASES.items():
            if re.search(rf"\b{re.escape(alias)}\b", norm):
                extracted["location"] = city
                break

    # Domaine
    for domain_label, triggers in DOMAIN_KEYWORDS.items():
        if any(re.search(rf"\b{re.escape(t)}\b", norm) for t in triggers):
            extracted["domain"] = domain_label
            break

    # Salaire minimum souhaité (« 300k », « au moins 250 000 FCFA »).
    extracted["salary_min"] = _extract_salary_min(raw_without_phrases)

    # Mots-clés résiduels significatifs
    tokens = re.findall(r"[a-z0-9\+\#\.]{2,}", norm)
    city_norm = normalize_token(extracted["location"] or "")
    ignored = STOPWORDS | {
        "stage", "emploi", "cdi", "cdd", "freelance", "experience", "junior",
        "senior", "remote", "teletravail", "academique", "professionnel",
        "presentiel", "hybride", "debutant", "expert", "confirme",
        "fcfa", "xaf", "cfa", "franc", "francs", "salaire", "paye",
        "remuneration", "minimum", "mille",
    }
    if city_norm:
        ignored.add(city_norm)
    extracted["keywords"] = [
        token
        for token in dict.fromkeys(tokens)
        if token not in ignored and not re.fullmatch(r"\d+(k|mille)?", token)
    ][:8]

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
        if key == "salary_min" and isinstance(value, int):
            display = f"{value:,}".replace(",", " ") + " FCFA"
        chips.append({"key": key, "label": label, "value": display})
    return chips


def _keyword_variants(term: str) -> list[str]:
    """Ajoute les synonymes utiles d'un mot-clé (SEO, JS, compta...)."""
    canon = canonical_skill(term)
    variants = {term}
    if canon:
        variants.add(canon)
    for alias, target in SKILL_SYNONYMS.items():
        if target == canon:
            variants.add(alias)
    return [variant for variant in variants if variant][:4]


def _domain_terms(domain: str | None) -> list[str]:
    if not domain:
        return []
    triggers = DOMAIN_KEYWORDS.get(domain, [])
    return [domain] + triggers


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
    wanted_salary = criteria.get("salary_min")
    if "salary_min" not in skip and wanted_salary:
        qs = qs.filter(
            Q(salary_max__gte=wanted_salary) | Q(salary_min__gte=wanted_salary)
        )

    # Exclusions explicites : -mot, NOT mot, sauf mot.
    if "keywords" not in skip:
        for term in criteria.get("exclude_keywords", []):
            qs = qs.exclude(
                Q(title__icontains=term)
                | Q(domain__icontains=term)
                | Q(description__icontains=term)
            )

    keyword_q = Q()
    search_terms: list[str] = []
    if "keywords" not in skip:
        for keyword in criteria["keywords"]:
            search_terms.extend(_keyword_variants(keyword))
        search_terms.extend(criteria.get("phrases", []))
    if "domain" not in skip:
        search_terms.extend(_domain_terms(criteria["domain"]))

    search_terms = list(dict.fromkeys(term for term in search_terms if term))
    if search_terms:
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
        (("location", "keywords", "domain"), ["Lieu", "Mots-clés", "Domaine"]),
        (
            ("location", "keywords", "domain", "work_mode", "contract_type", "salary_min"),
            ["Lieu", "Mots-clés", "Domaine", "Contrat", "Mode de travail", "Salaire"],
        ),
        (
            (
                "location", "keywords", "domain", "work_mode", "contract_type",
                "internship_type", "experience_level", "salary_min",
            ),
            ["Lieu", "Mots-clés", "Domaine", "Contrat", "Mode de travail", "Niveau", "Type de stage", "Salaire"],
        ),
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
    keywords = [canonical_skill(k) for k in (criteria or {}).get("keywords", []) if k]
    phrases = [normalize_token(p) for p in (criteria or {}).get("phrases", []) if p]
    domain = normalize_token((criteria or {}).get("domain") or "")
    location = normalize_token((criteria or {}).get("location") or "")
    wanted_type = (criteria or {}).get("opportunity_type")
    now = timezone.now()

    def relevance(opportunity) -> tuple:
        title = canonical_skill(opportunity.title)
        description = normalize_token(opportunity.description or "")
        opp_domain = normalize_token(opportunity.domain or "")
        skills = " ".join(canonical_skill(s.name) for s in opportunity.required_skills.all())
        score = 0.0

        for keyword in keywords:
            if not keyword:
                continue
            if keyword in title:
                score += 6
            elif keyword in skills:
                score += 4
            elif keyword in opp_domain:
                score += 3
            elif keyword in description:
                score += 1.5

        for phrase in phrases:
            if phrase and phrase in normalize_token(opportunity.title):
                score += 7
            elif phrase and phrase in description:
                score += 3

        if domain and domain in opp_domain:
            score += 4
        if location and location in normalize_token(opportunity.location_city or ""):
            score += 2
        if wanted_type and opportunity.opportunity_type == wanted_type:
            score += 2
        wanted_salary = (criteria or {}).get("salary_min")
        if wanted_salary:
            top_salary = opportunity.salary_max or opportunity.salary_min or 0
            if top_salary >= wanted_salary:
                score += 1.5

        # Fraîcheur : petit bonus aux offres récentes (max 1,5 point).
        published = opportunity.published_at or opportunity.created_at
        if published:
            age_days = max(0.0, (now - published).total_seconds() / 86400)
            score += max(0.0, 1.5 - min(1.5, age_days / 30))

        return (round(score, 2), published)

    return sorted(opportunities, key=relevance, reverse=True)


def explain_prime_search(
    query: str,
    criteria_display: list[dict],
    count: int,
    notice: str | None,
    relaxed: bool,
    removed: list[str],
) -> dict | None:
    """Guidage Gemini optionnel : les résultats restent calculés par le moteur."""
    chips = []
    for chip in criteria_display[:8]:
        value = chip.get("values") or chip.get("value") or ""
        if isinstance(value, list):
            value = ", ".join(str(v) for v in value)
        chips.append(f"{chip.get('label', '')} : {value}".strip())
    llm = try_llm_json(
        "Tu es PrimeSearch Coach sur Prime Job (plateforme emploi/stages/services au Cameroun et en Afrique). "
        "Les résultats ont déjà été trouvés par le moteur : ne promets pas de résultats supplémentaires et "
        "n'invente aucune offre. Retourne uniquement un JSON avec les clés summary (string, 1 ou 2 phrases) "
        "et tip (string, 1 conseil court). Réponds en français.",
        f"Recherche de l'utilisateur : {query}. "
        f"Critères détectés : {' | '.join(chips) or 'aucun critère précis'}. "
        f"Résultats affichés : {count}. Recherche élargie : {'oui' if relaxed else 'non'}. "
        f"Critères retirés : {', '.join(removed) or 'aucun'}. "
        f"Message du moteur : {notice or 'aucun'}.",
    )
    if not llm:
        return None
    summary = str(llm.get("summary", "")).strip()
    tip = str(llm.get("tip", "")).strip()
    if not summary and not tip:
        return None
    out: dict = {}
    if summary:
        out["summary"] = summary
    if tip:
        out["tip"] = tip
    return out
