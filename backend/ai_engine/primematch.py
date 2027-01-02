"""PrimeMatch — score de compatibilité candidat / opportunité.

Le moteur combine plusieurs signaux interprétables :

1. **Compétences** : correspondance exacte, synonymes, compétences proches
   (même famille métier) et recoupement partiel de libellés.
2. **Expérience** : années déclarées face au minimum demandé.
3. **Localisation** : ville, villes souhaitées, télétravail et hybride.

Le score reste volontairement explicable : chaque point est rattaché à une
preuve (compétence trouvée, proche, manquante) et accompagné de conseils
concrets. Aucune décision n'est automatisée : le score aide à prioriser.
"""

import re
import unicodedata

from .llm_adapter import get_last_llm_meta, try_llm_json

# Synonymes et graphies fréquentes rencontrées dans les offres et les profils.
SKILL_SYNONYMS = {
    "js": "javascript",
    "ts": "typescript",
    "py": "python",
    "reactjs": "react",
    "react.js": "react",
    "react js": "react",
    "nextjs": "next.js",
    "next js": "next.js",
    "nodejs": "node.js",
    "node js": "node.js",
    "drf": "django rest framework",
    "postgres": "postgresql",
    "pg": "postgresql",
    "html5": "html",
    "css3": "css",
    "ml": "machine learning",
    "ia": "intelligence artificielle",
    "ai": "intelligence artificielle",
    "ui/ux": "ux design",
    "ui ux": "ux design",
    "compta": "comptabilite",
    "rh": "ressources humaines",
    "sirh": "ressources humaines",
    "seo": "referencement naturel",
    "sea": "publicite en ligne",
    "ads": "publicite en ligne",
    "ga": "google analytics",
    "powerbi": "power bi",
    "excel avance": "excel",
    "ms office": "microsoft office",
    "word": "microsoft word",
    "office 365": "microsoft office",
    "gestion de projet": "gestion de projet",
    "pm": "gestion de projet",
    "scrum master": "scrum",
    "ux": "ux design",
    "ui": "ui design",
    "infographie": "design graphique",
    "graphisme": "design graphique",
    "community manager": "gestion des reseaux sociaux",
    "community management": "gestion des reseaux sociaux",
    "customer success": "relation client",
    "service client": "relation client",
    "accueil client": "relation client",
    "vente": "commerce",
    "commercial": "commerce",
    "negociation commerciale": "negociation",
    "anglais courant": "anglais",
    "english": "anglais",
    "francais": "francais",
}

# Familles de compétences : une compétence proche compte partiellement.
SKILL_FAMILIES = {
    "frontend": {
        "html", "css", "javascript", "typescript", "react", "next.js", "vue",
        "angular", "svelte", "tailwind css", "bootstrap", "sass",
    },
    "backend": {
        "python", "django", "django rest framework", "flask", "fastapi",
        "node.js", "express", "php", "laravel", "java", "spring boot", "c#",
        ".net", "ruby", "rails", "go", "rust",
    },
    "data": {
        "sql", "postgresql", "mysql", "mongodb", "sqlite", "pandas", "numpy",
        "power bi", "tableau", "excel", "machine learning", "intelligence artificielle",
        "data science", "etl", "big data", "spark",
    },
    "design": {
        "ux design", "ui design", "figma", "adobe xd", "photoshop",
        "illustrator", "indesign", "design graphique", "canva", "maquettage",
    },
    "marketing": {
        "marketing digital", "referencement naturel", "publicite en ligne",
        "google analytics", "gestion des reseaux sociaux", "copywriting",
        "content marketing", "email marketing", "crm", "hubspot",
    },
    "finance": {
        "comptabilite", "audit", "finance", "controle de gestion", "fiscalite",
        "sage", "sap", "tresorerie", "budget", "analyse financiere",
    },
    "rh": {
        "ressources humaines", "recrutement", "paie", "gestion administrative",
        "droit du travail", "sirh", "formation",
    },
    "vente": {
        "commerce", "negociation", "relation client", "prospection",
        "developpement commercial", "vente", "crm",
    },
    "gestion": {
        "gestion de projet", "scrum", "kanban", "agile", "planification",
        "organisation", "coordination", "suivi de projet", "prince2", "pmp",
    },
    "soft": {
        "communication", "travail en equipe", "leadership", "adaptabilite",
        "resolution de problemes", "esprit critique", "creativite",
        "gestion du temps", "autonomie", "organisation",
    },
}

DEFAULT_WEIGHTS = {
    "skills": 0.70,
    "experience": 0.20,
    "location": 0.10,
}

# Une compétence citée dans le titre ou le domaine de l'offre est structurante :
# elle pèse davantage qu'une compétence secondaire listée en vrac.
CORE_SKILL_WEIGHT = 1.6
STANDARD_SKILL_WEIGHT = 1.0



def normalize_token(value: str) -> str:
    text = unicodedata.normalize("NFKD", value or "").encode("ascii", "ignore").decode("ascii")
    text = re.sub(r"\s+", " ", text.strip().lower())
    return SKILL_SYNONYMS.get(text, text)


def canonical_skill(value: str) -> str:
    """Normalise un libellé pour comparer « Next.js », « next js » et « NextJS »."""
    text = normalize_token(value)
    text = text.replace("’", "'")
    text = re.sub(r"[^a-z0-9+#]+", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return SKILL_SYNONYMS.get(text, text)


def skill_family(value: str) -> str | None:
    canon = canonical_skill(value)
    for family, members in SKILL_FAMILIES.items():
        if canon in members:
            return family
    return None


def get_primematch_weights() -> dict:
    """Lit la pondération configurable depuis PlatformSetting ou retourne 70/20/10."""
    try:
        from moderation.models import PlatformSetting

        setting = PlatformSetting.objects.filter(key="primematch_weights").first()
        if setting and isinstance(setting.value, dict):
            s = float(setting.value.get("skills", 0.70))
            e = float(setting.value.get("experience", 0.20))
            l = float(setting.value.get("location", 0.10))
            total = s + e + l
            if total > 0:
                return {"skills": s / total, "experience": e / total, "location": l / total}
    except Exception:
        pass
    return DEFAULT_WEIGHTS


def _tokens(value: str) -> set[str]:
    return {token for token in canonical_skill(value).split(" ") if len(token) >= 3}


def _skill_relation(required: str, candidate: str) -> tuple[str, float]:
    """Retourne (type de correspondance, poids) entre deux libellés."""
    req = canonical_skill(required)
    cand = canonical_skill(candidate)
    if not req or not cand:
        return ("none", 0.0)
    if req == cand:
        return ("exact", 1.0)
    req_tokens, cand_tokens = _tokens(req), _tokens(cand)
    if req_tokens and cand_tokens and (req_tokens <= cand_tokens or cand_tokens <= req_tokens):
        return ("proche", 0.75)
    family = skill_family(req)
    if family and family == skill_family(cand):
        return ("famille", 0.55)
    if req_tokens & cand_tokens:
        return ("partiel", 0.35)
    return ("none", 0.0)


def _coverage_for_required_skills(
    candidate_skills: list[str],
    required_skills: list[str],
    core_skills: set[str] | None = None,
) -> dict:
    """Calcule la couverture pondérée et les preuves pour chaque compétence exigée.

    ``core_skills`` contient les libellés canoniques jugés structurants pour le
    poste (présents dans le titre ou le domaine) : ils comptent 1,6 fois plus.
    """
    matched: list[str] = []
    related: list[dict] = []
    missing: list[str] = []
    evidence: list[dict] = []
    core_skills = core_skills or set()
    weighted_credit = 0.0
    total_weight = 0.0

    for required in required_skills:
        best_type, best_weight, best_candidate = "none", 0.0, ""
        for candidate in candidate_skills:
            relation, weight = _skill_relation(required, candidate)
            if weight > best_weight:
                best_type, best_weight, best_candidate = relation, weight, candidate
        importance = CORE_SKILL_WEIGHT if canonical_skill(required) in core_skills else STANDARD_SKILL_WEIGHT
        total_weight += importance
        weighted_credit += best_weight * importance
        evidence.append(
            {
                "required": required,
                "candidate": best_candidate,
                "match": best_type,
                "credit": round(best_weight * 100),
                "importance": "essentielle" if importance > 1 else "standard",
                "weight": importance,
            }
        )
        if best_type == "exact":
            matched.append(required)
        elif best_type in {"proche", "famille", "partiel"}:
            related.append(
                {
                    "required": required,
                    "candidate": best_candidate,
                    "relation": best_type,
                    "credit": round(best_weight * 100),
                    "importance": "essentielle" if importance > 1 else "standard",
                }
            )
        else:
            missing.append(required)

    ratio = (weighted_credit / total_weight) if total_weight else 0.0
    return {
        "ratio": ratio,
        "matched": matched,
        "related": related,
        "missing": missing,
        "evidence": evidence,
    }


def _core_skills(opportunity, required_skills: list[str]) -> set[str]:
    """Repère les compétences structurantes citées dans le titre ou le domaine."""
    haystack = canonical_skill(
        f"{getattr(opportunity, 'title', '') or ''} {getattr(opportunity, 'domain', '') or ''}"
    )
    core = set()
    for skill in required_skills:
        canon = canonical_skill(skill)
        if canon and canon in haystack:
            core.add(canon)
    return core


def _description_coverage(candidate_skills: list[str], opportunity) -> dict:
    """Fallback quand l'offre n'a pas de compétences taggées : lit le texte."""
    text = canonical_skill(
        f"{opportunity.title} {opportunity.domain or ''} {opportunity.description or ''}"
    )
    hits = []
    for skill in candidate_skills:
        canon = canonical_skill(skill)
        if canon and canon in text:
            hits.append(skill)
    # Un profil fourni est mieux valorisé qu'un profil vide, sans dépasser 100.
    ratio = min(1.0, len(hits) / 3.0) if candidate_skills else 0.4
    return {"ratio": ratio, "matched": hits, "related": [], "missing": [], "evidence": []}


def _experience_signal(candidate_years: float, required_years: float) -> tuple[float, str]:
    if not required_years:
        return 100.0, "Aucun minimum d'expérience exigé."
    if candidate_years >= required_years:
        bonus = min(100.0, 100.0 + min(5.0, (candidate_years - required_years) * 0.5))
        return round(bonus, 1), "Votre expérience couvre le minimum demandé."
    ratio = max(0.15, candidate_years / required_years)
    return round(ratio * 100, 1), (
        f"Encore {round(max(0.0, required_years - candidate_years), 1)} an(s) pour atteindre "
        "le minimum demandé : valorisez vos projets et missions équivalentes."
    )


def _location_signal(candidate_profile, opportunity) -> tuple[float, str]:
    opp_city = normalize_token(getattr(opportunity, "location_city", ""))
    work_mode = getattr(opportunity, "work_mode", "")
    cand_city = normalize_token(getattr(candidate_profile.user, "city", ""))
    desired_cities = [normalize_token(c) for c in (candidate_profile.desired_locations or [])]

    if work_mode == "teletravail":
        return 100.0, "Poste en télétravail : la distance ne bloque pas."
    if opp_city and (opp_city == cand_city or opp_city in desired_cities):
        return 100.0, f"Poste dans votre zone ({getattr(opportunity, 'location_city', '')})."
    if work_mode == "hybride":
        return 65.0, "Poste hybride : vérifiez les jours de présence sur site."
    if not desired_cities and not cand_city:
        return 60.0, "Ajoutez votre ville et vos zones souhaitées pour affiner le score."
    return 25.0, "Poste éloigné de votre zone : étudiez la mobilité ou le télétravail."


def _confidence(candidate_skills: list[str], required_skills: list[str], candidate_profile) -> int:
    score = 40
    if required_skills:
        score += 25
    elif getattr(candidate_profile, "headline", ""):
        score += 10
    if len(candidate_skills) >= 3:
        score += 15
    elif candidate_skills:
        score += 8
    if getattr(candidate_profile, "headline", ""):
        score += 8
    if getattr(candidate_profile, "years_of_experience", 0):
        score += 7
    if getattr(candidate_profile.user, "city", ""):
        score += 5
    return max(0, min(100, score))


# --------------------------------------------------------------------------
# Signaux complémentaires : intitulé, contrat, complétude du profil
# --------------------------------------------------------------------------

ROLE_STOPWORDS = {
    "de", "du", "des", "la", "le", "les", "un", "une", "et", "en", "pour",
    "with", "and", "the", "of", "a", "au", "aux", "chez", "poste", "offre",
    "emploi", "stage", "junior", "senior", "confirme", "debutant", "h/f",
}

FAMILY_ROLES = {
    "frontend": ["Développeur front-end", "Intégrateur web", "Développeur mobile"],
    "backend": ["Développeur back-end", "Ingénieur logiciel", "Développeur API"],
    "data": ["Data analyst", "Data scientist", "Analyste BI"],
    "design": ["Designer UI/UX", "Graphiste", "Directeur artistique"],
    "marketing": ["Chargé de marketing digital", "Community manager", "Rédacteur web"],
    "finance": ["Comptable", "Contrôleur de gestion", "Analyste financier"],
    "rh": ["Chargé de recrutement", "Gestionnaire RH", "Responsable paie"],
    "vente": ["Commercial terrain", "Chargé de clientèle", "Business developer"],
    "gestion": ["Chef de projet", "Scrum master", "Coordinateur de projet"],
    "soft": ["Assistant de direction", "Chargé de coordination"],
}


def _role_alignment(candidate_profile, opportunity) -> tuple[int, str]:
    """Compare l'intitulé du profil candidat au titre du poste."""
    headline = canonical_skill(getattr(candidate_profile, "headline", "") or "")
    title = canonical_skill(getattr(opportunity, "title", "") or "")
    headline_tokens = {
        token for token in headline.split() if len(token) >= 3 and token not in ROLE_STOPWORDS
    }
    title_tokens = {
        token for token in title.split() if len(token) >= 3 and token not in ROLE_STOPWORDS
    }
    if not headline_tokens:
        return 50, "Ajoutez un titre de profil (ex. « Développeur web junior ») pour affiner la comparaison."
    if not title_tokens:
        return 60, "Le titre de l'offre est trop court pour comparer précisément les intitulés."
    overlap = headline_tokens & title_tokens
    if overlap:
        score = min(100, 65 + 17 * len(overlap))
        return score, (
            "Votre intitulé de profil rejoint celui du poste ("
            + ", ".join(sorted(overlap)[:3])
            + ")."
        )
    return 42, (
        "Intitulé éloigné du poste : reprenez les mots du métier visé dans votre titre de profil, "
        "sans renier votre parcours."
    )


def _contract_fit(candidate_profile, opportunity) -> tuple[int, str]:
    """Vérifie la cohérence entre contrats souhaités et type de contrat proposé."""
    if getattr(opportunity, "opportunity_type", "") == "STAGE":
        return 88, "Stage : vérifiez la durée, la convention et la gratification."
    wanted = {
        normalize_token(value)
        for value in (getattr(candidate_profile, "desired_contract_types", None) or [])
        if value
    }
    contract = normalize_token(getattr(opportunity, "contract_type", "") or "")
    if not wanted:
        return 60, "Précisez vos contrats souhaités (CDI, CDD, freelance, temps partiel)."
    if contract and contract in wanted:
        return 100, f"Le contrat proposé ({contract.upper()}) fait partie de vos préférences."
    if contract:
        return 42, (
            f"Le contrat proposé ({contract.upper()}) ne figure pas dans vos préférences : "
            "élargissez-les si vous restez ouvert."
        )
    return 65, "Le contrat n'est pas précisé dans l'offre : demandez-le avant de postuler."


def _profile_completeness(candidate_profile, candidate_skills: list[str]) -> tuple[int, list[dict]]:
    """Mesure la complétude du profil et liste les éléments manquants."""
    user = getattr(candidate_profile, "user", None)
    checks = [
        ("Titre de profil", bool(getattr(candidate_profile, "headline", "")), 15),
        ("Au moins 3 compétences", len(candidate_skills) >= 3, 25),
        ("Années d'expérience renseignées", bool(getattr(candidate_profile, "years_of_experience", 0)), 10),
        ("Ville renseignée", bool(getattr(user, "city", "")), 10),
        ("Zones souhaitées", bool(getattr(candidate_profile, "desired_locations", None)), 10),
        ("Langues parlées", bool(getattr(candidate_profile, "languages", None)), 10),
        ("Expériences détaillées", bool(getattr(candidate_profile, "experiences", None)), 10),
        ("CV importé", bool(getattr(candidate_profile, "cv_file", None)), 10),
    ]
    total = sum(weight for _, done, weight in checks if done)
    checklist = [
        {"label": label, "done": done, "weight": weight}
        for label, done, weight in checks
    ]
    return total, checklist


def _adjacent_roles(candidate_skills: list[str], opportunity) -> list[str]:
    """Suggère des intitulés voisins cohérents avec les compétences du candidat."""
    families = {skill_family(skill) for skill in candidate_skills}
    families.discard(None)
    current = canonical_skill(getattr(opportunity, "title", "") or "")
    suggestions: list[str] = []
    for family in sorted(families):
        for role in FAMILY_ROLES.get(family, []):
            if canonical_skill(role) in current:
                continue
            if role not in suggestions:
                suggestions.append(role)
    return suggestions[:4]


def _quick_wins(
    candidate_skills: list[str],
    missing: list[str],
    related: list[dict],
    role_score: int,
    contract_score: int,
    location_score: int,
    completion: int,
    checklist: list[dict],
) -> list[dict]:
    """Trois à quatre actions à fort impact, classées par effet attendu."""
    wins: list[dict] = []
    if missing:
        wins.append(
            {
                "action": f"Prouver « {missing[0]} »",
                "impact": "Élevé",
                "why": "Compétence exigée absente de votre profil (poids fort dans le score).",
            }
        )
    if related:
        wins.append(
            {
                "action": f"Reformuler « {related[0]['candidate']} » en « {related[0]['required']} »",
                "impact": "Élevé",
                "why": "Compétence transférable sous-exploitée : le vocabulaire de l'offre compte.",
            }
        )
    if len(candidate_skills) < 3:
        wins.append(
            {
                "action": "Ajouter 4 à 6 compétences vérifiables",
                "impact": "Élevé",
                "why": "Les compétences pèsent 70 % du score PrimeMatch.",
            }
        )
    undone = next((item for item in checklist if not item["done"]), None)
    if undone:
        wins.append(
            {
                "action": f"Compléter : {undone['label'].lower()}",
                "impact": "Moyen",
                "why": f"Profil complété à {completion} % : chaque bloc renforce la crédibilité.",
            }
        )
    if role_score < 60:
        wins.append(
            {
                "action": "Aligner votre titre de profil sur le métier visé",
                "impact": "Moyen",
                "why": "Un intitulé proche du poste améliore le tri et la lisibilité du CV.",
            }
        )
    if contract_score < 60:
        wins.append(
            {
                "action": "Mettre à jour vos contrats souhaités",
                "impact": "Moyen",
                "why": "Vous risquez d'écarter des offres pourtant compatibles.",
            }
        )
    if location_score < 60:
        wins.append(
            {
                "action": "Ajouter une zone de mobilité ou viser le télétravail",
                "impact": "Moyen",
                "why": "La localisation peut bloquer une candidature par ailleurs solide.",
            }
        )
    return wins[:4]


def _interview_focus(
    matched: list[str],
    related: list[dict],
    missing: list[str],
    must_have: list[str],
) -> list[str]:
    """Prépare les thèmes d'entretien prioritaires pour ce poste."""
    focus: list[str] = []
    if must_have:
        focus.append(
            "Maîtriser les sujets essentiels du poste : " + ", ".join(must_have[:4]) + "."
        )
    if matched:
        focus.append(
            "Préparer une réalisation chiffrée pour " + ", ".join(matched[:3]) + "."
        )
    for item in related[:2]:
        focus.append(
            f"Assumer le transfert {item['candidate']} → {item['required']} avec un exemple concret."
        )
    if missing:
        focus.append(
            "Anticiper la question sur " + ", ".join(missing[:3]) + " : montrer un plan d'apprentissage."
        )
    focus.append("Préparer 3 récits STAR et une question pertinente sur les priorités de l'équipe.")
    return focus


def _match_ai_coach(
    opportunity,
    total_score: int,
    verdict: str,
    matched_skills: list[str],
    missing_skills: list[str],
    advice: list[str],
    quick_wins: list[dict],
) -> dict | None:
    """Conseil Gemini optionnel : le score reste déterministe, le texte est enrichi."""
    actions = [item.get("action", "") for item in quick_wins[:3] if item.get("action")]
    llm = try_llm_json(
        "Tu es PrimeMatch Coach sur Prime Job (plateforme emploi/stages/services au Cameroun et en Afrique). "
        "Le score a été calculé par le moteur : ne le modifie pas et ne promets rien. "
        "Retourne uniquement un JSON avec les clés message (string) et priorities (liste de 2 à 4 conseils courts). "
        "Réponds en français, de façon concrète, bienveillante et vérifiable.",
        f"Poste visé : {getattr(opportunity, 'title', '')}. "
        f"Score PrimeMatch : {total_score}/100 — {verdict}. "
        f"Compétences validées : {', '.join(matched_skills) or 'aucune'}. "
        f"Compétences manquantes : {', '.join(missing_skills) or 'aucune'}. "
        f"Actions déjà suggérées : {', '.join(actions) or 'aucune'}. "
        f"Conseils du moteur : {' | '.join(advice[:3])}",
    )
    if not llm:
        return None
    message = str(llm.get("message", "")).strip()
    raw_priorities = llm.get("priorities")
    priorities = []
    if isinstance(raw_priorities, list):
        priorities = [str(item).strip() for item in raw_priorities if str(item).strip()][:4]
    if not message and not priorities:
        return None
    return {"message": message, "priorities": priorities}


def compute_match_score(candidate_profile, opportunity, include_ai_coach: bool = False) -> dict:
    """Calcule un score PrimeMatch explicable entre un candidat et une opportunité."""
    weights = get_primematch_weights()

    candidate_skills_raw = [s.name for s in candidate_profile.skills.all()]
    required_skills_raw = [s.name for s in opportunity.required_skills.all()]

    core = _core_skills(opportunity, required_skills_raw)
    if required_skills_raw:
        coverage = _coverage_for_required_skills(candidate_skills_raw, required_skills_raw, core)
    else:
        coverage = _description_coverage(candidate_skills_raw, opportunity)

    matched_skills = coverage["matched"]
    related_skills = coverage["related"]
    missing_skills = coverage["missing"]
    skills_score = round(coverage["ratio"] * 100, 1)

    # Expérience (20 %)
    cand_years = float(getattr(candidate_profile, "years_of_experience", 0) or 0)
    req_years = float(getattr(opportunity, "min_experience_years", 0) or 0)
    experience_score, experience_note = _experience_signal(cand_years, req_years)

    # Localisation (10 %)
    location_score, location_note = _location_signal(candidate_profile, opportunity)

    # Signaux complémentaires (informatifs, non pondérés dans le score global).
    role_score, role_note = _role_alignment(candidate_profile, opportunity)
    contract_score, contract_note = _contract_fit(candidate_profile, opportunity)
    completion, checklist = _profile_completeness(candidate_profile, candidate_skills_raw)

    total_score = round(
        skills_score * weights["skills"]
        + experience_score * weights["experience"]
        + location_score * weights["location"],
        1,
    )

    if total_score >= 80:
        verdict = "Très forte compatibilité"
        band = "excellent"
    elif total_score >= 60:
        verdict = "Bonne compatibilité"
        band = "bon"
    elif total_score >= 40:
        verdict = "Compatibilité modérée"
        band = "moyen"
    else:
        verdict = "Compatibilité faible — compétences complémentaires requises"
        band = "faible"

    strengths = []
    if matched_skills:
        strengths.append("Compétences exigées déjà présentes : " + ", ".join(matched_skills) + ".")
    if related_skills:
        strengths.append(
            "Compétences proches transférables : "
            + ", ".join(
                f"{item['candidate']} → {item['required']}" for item in related_skills[:4]
            )
            + "."
        )
    if experience_score >= 100:
        strengths.append(experience_note)
    if location_score >= 100:
        strengths.append(location_note)
    if role_score >= 80:
        strengths.append(role_note)
    if contract_score >= 88:
        strengths.append(contract_note)

    gaps = []
    if missing_skills:
        gaps.append("Compétences à acquérir ou à prouver : " + ", ".join(missing_skills) + ".")
    if experience_score < 100:
        gaps.append(experience_note)
    if location_score < 60:
        gaps.append(location_note)
    if role_score < 60:
        gaps.append(role_note)
    if contract_score < 60:
        gaps.append(contract_note)

    advice = []
    if missing_skills:
        advice.append(
            "Suivez une formation courte ou réalisez un mini-projet démontrant "
            + ", ".join(missing_skills[:2])
            + " ; ajoutez-le à votre profil."
        )
    if related_skills:
        advice.append(
            "Reformulez vos compétences proches dans votre CV avec le vocabulaire de l'offre "
            "pour gagner en lisibilité (par exemple : "
            + related_skills[0]["candidate"]
            + " → "
            + related_skills[0]["required"]
            + ")."
        )
    if not candidate_skills_raw:
        advice.append("Ajoutez 4 à 6 compétences vérifiables dans votre profil : c'est le signal le plus pondéré.")
    if total_score < 60:
        advice.append("Ciblez aussi des offres où 70 % des compétences exigées sont déjà les vôtres.")
    if completion < 100:
        advice.append(
            f"Complétez votre profil ({completion} %) : "
            + ", ".join(item["label"].lower() for item in checklist if not item["done"])[:180]
            + "."
        )
    advice.append("Postulez avec un CV adapté au poste : reprenez les verbes d'action et les mots-clés de l'annonce.")

    confidence = _confidence(candidate_skills_raw, required_skills_raw, candidate_profile)
    confidence = round(min(100, confidence * 0.75 + completion * 0.25))

    must_have = [
        item["required"]
        for item in coverage["evidence"]
        if item.get("importance") == "essentielle"
    ]
    quick_wins = _quick_wins(
        candidate_skills_raw,
        missing_skills,
        related_skills,
        role_score,
        contract_score,
        location_score,
        completion,
        checklist,
    )
    adjacent_roles = _adjacent_roles(candidate_skills_raw, opportunity)
    interview_focus = _interview_focus(matched_skills, related_skills, missing_skills, must_have)

    result = {
        "total_score": total_score,
        "verdict": verdict,
        "score_band": band,
        "confidence": confidence,
        "weights": {
            "skills": round(weights["skills"] * 100),
            "experience": round(weights["experience"] * 100),
            "location": round(weights["location"] * 100),
        },
        "breakdown": {
            "skills_score": skills_score,
            "experience_score": experience_score,
            "location_score": location_score,
        },
        "signals": {
            "role_alignment": {"score": role_score, "note": role_note},
            "contract_fit": {"score": contract_score, "note": contract_note},
        },
        "profile_completion": completion,
        "profile_checklist": checklist,
        "must_have_skills": must_have,
        "adjacent_roles": adjacent_roles,
        "interview_focus": interview_focus,
        "quick_wins": quick_wins,
        "matched_skills": matched_skills,
        "related_skills": related_skills,
        "missing_skills": missing_skills,
        "skill_evidence": coverage["evidence"],
        "strengths": strengths,
        "gaps": gaps,
        "advice": advice,
        "experience_note": experience_note,
        "location_note": location_note,
        "role_note": role_note,
        "contract_note": contract_note,
        "note": (
            "Score indicatif et explicable, fondé sur les données déclarées. "
            "Il ne remplace pas l'évaluation humaine."
        ),
    }
    # IMPORTANT : l'appel Gemini n'est déclenché que pour la vue détaillée d'une offre
    # (include_ai_coach=True), jamais en boucle dans les sérialiseurs ou la liste des
    # recommandations (ce qui provoquait des dizaines d'appels HTTP et des timeouts).
    result["ai_source"] = "local"
    if include_ai_coach:
        ai_coach = _match_ai_coach(
            opportunity, total_score, verdict, matched_skills, missing_skills, advice, quick_wins
        )
        if ai_coach:
            result["ai_coach"] = ai_coach
            result["ai_source"] = get_last_llm_meta()["ai_source"]
    return result
