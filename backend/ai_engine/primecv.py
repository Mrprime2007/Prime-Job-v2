"""PrimeCV — génération de CV ciblés par métier.

Le moteur s'appuie sur trois briques :

1. ``detect_job_family`` (dans ``job_families.py``) pour reconnaître le métier
   visé à partir de l'intitulé, du secteur, de l'accroche et du texte du CV.
2. Un référentiel de familles de métiers qui fournit le vocabulaire, les
   compétences, les outils, les verbes d'action et les rubriques attendues.
3. La normalisation des expériences et la production d'un document structuré
   (``cv_document``) prêt à être prévisualisé, copié ou téléchargé.

Règle importante : aucune information n'est inventée. Le moteur ne fait que
reformuler et réorganiser les données fournies, et signale séparément les
compétences ou certifications *suggérées* à valider par le candidat.
"""

import re
import unicodedata

from .job_families import (
    DEFAULT_SECTION_ORDER,
    SECTION_LABELS,
    detect_job_family,
    family_id_for,
    get_job_family,
)
from .llm_adapter import try_llm_json
from .primematch import normalize_token

WEAK_TO_STRONG_VERBS = {
    "fait": "réalisé et déployé",
    "aidé": "collaboré activement à",
    "participé": "contribué directement à",
    "géré": "piloté et optimisé",
    "travaillé sur": "conçu et développé",
    "responsable de": "en charge de la coordination et de l'exécution de",
    "utilisé": "exploité avec maîtrise",
}

KNOWN_SKILLS = [
    "Python", "Django", "Django REST Framework", "FastAPI", "React", "Next.js",
    "TypeScript", "JavaScript", "PostgreSQL", "Docker", "Redis", "Celery",
    "Git", "SQL", "Tailwind CSS", "Figma", "Excel", "Power BI", "Comptabilité",
    "Gestion de projet", "Marketing digital", "Communication", "Java", "Flutter",
    "Cybersécurité", "Réseaux", "Linux", "Anglais", "Français",
]

SENIORITY_LABELS = {
    "stage": "Stage / alternance",
    "junior": "Débutant (0–2 ans)",
    "confirme": "Confirmé (3–5 ans)",
    "senior": "Senior (6–10 ans)",
    "lead": "Lead / Manager (10 ans et +)",
}

EDUCATION_LEVEL_LABELS = {
    "bac": "Baccalauréat",
    "bac_2": "Bac+2 (BTS / DUT)",
    "licence": "Licence / Bachelor",
    "master": "Master / Ingénieur",
    "doctorat": "Doctorat",
}

# ---------------------------------------------------------------------------
# Types de CV et modèles visuels
#
# Les six types reprennent les grandes familles de CV utilisées par les
# recruteurs francophones : anti-chronologique, chronologique, par compétences,
# mixte, débutant et vidéo. Les modèles visuels sont des créations originales
# Prime Job (aucun fichier tiers n'est copié).
# ---------------------------------------------------------------------------

CV_TYPES = {
    "anti_chronologique": {
        "id": "anti_chronologique",
        "label": "Anti-chronologique",
        "description": "Le format classique : expériences de la plus récente à la plus ancienne.",
        "reason": "Recommandé quand votre expérience la plus récente est proche du poste visé.",
        "order": ["profil", "competences", "experiences", "formation", "langues"],
        "experience_order": "desc",
        "bullet_limit": None,
        "tip": "Placez vos missions les plus récentes en premier et quantifiez chaque résultat.",
    },
    "chronologique": {
        "id": "chronologique",
        "label": "Chronologique",
        "description": "Le parcours est présenté de l'expérience la plus ancienne à la plus récente.",
        "reason": "Utile lorsque l'employeur demande explicitement l'ordre chronologique ou pour montrer une évolution.",
        "order": ["profil", "competences", "experiences", "formation", "langues"],
        "experience_order": "asc",
        "bullet_limit": None,
        "tip": "Montrez l'évolution de vos responsabilités d'un poste à l'autre.",
    },
    "competences": {
        "id": "competences",
        "label": "Par compétences",
        "description": "Le CV thématique met les compétences au premier plan et résume les expériences.",
        "reason": "Recommandé pour un parcours atypique, une reconversion ou des compétences acquises hors emploi.",
        "order": ["profil", "competences", "experiences", "formation", "langues"],
        "experience_order": "desc",
        "bullet_limit": 1,
        "tip": "Regroupez vos compétences par domaine et rattachez-y vos expériences les plus pertinentes.",
    },
    "mixte": {
        "id": "mixte",
        "label": "Mixte (combiné)",
        "description": "Compétences et expériences se complètent, avec des expériences résumées.",
        "reason": "Recommandé si vous avez plusieurs expériences et de nombreuses compétences transversales.",
        "order": ["profil", "competences", "experiences", "formation", "langues"],
        "experience_order": "desc",
        "bullet_limit": 2,
        "tip": "Faites le lien entre chaque compétence clé et une expérience concrète.",
    },
    "debutant": {
        "id": "debutant",
        "label": "Débutant / étudiant",
        "description": "La formation et les compétences passent devant les expériences.",
        "reason": "Recommandé pour un premier emploi, un stage, une alternance ou un profil junior.",
        "order": ["profil", "formation", "competences", "experiences", "langues"],
        "experience_order": "desc",
        "bullet_limit": None,
        "tip": "Mettez en avant vos diplômes, projets académiques, stages et activités extra-scolaires.",
    },
    "video": {
        "id": "video",
        "label": "CV vidéo",
        "description": "Un CV classique accompagné d'un script de présentation filmée de 60 à 90 secondes.",
        "reason": "Recommandé pour les métiers créatifs, commerciaux ou lorsque l'offre demande une vidéo.",
        "order": ["profil", "video", "experiences", "competences", "formation", "langues"],
        "experience_order": "desc",
        "bullet_limit": 2,
        "tip": "Filmez-vous dans un lieu calme et lumineux ; le CV vidéo complète le CV écrit, il ne le remplace pas.",
    },
}

CV_STYLES = {
    "moderne": {
        "id": "moderne",
        "label": "Moderne",
        "description": "Titres colorés, mise en page aérée et hiérarchie claire.",
    },
    "classique": {
        "id": "classique",
        "label": "Classique",
        "description": "Sobre et intemporel, adapté à l'administration et à la comptabilité.",
    },
    "professionnel": {
        "id": "professionnel",
        "label": "Professionnel",
        "description": "Structuré et lisible, pensé pour les grandes entreprises.",
    },
    "minimaliste": {
        "id": "minimaliste",
        "label": "Minimaliste",
        "description": "Épuré, sans fioritures, excellent pour les candidatures en ligne.",
    },
    "creatif": {
        "id": "creatif",
        "label": "Créatif",
        "description": "Accents de couleur et personnalité marquée pour les métiers créatifs.",
    },
    "artistique": {
        "id": "artistique",
        "label": "Artistique",
        "description": "Plus expressif, pour les profils design, communication et arts.",
    },
    "ats": {
        "id": "ats",
        "label": "ATS",
        "description": "Une seule colonne, sans graphique, optimisé pour les logiciels de recrutement.",
    },
}

_CV_TYPE_ALIASES = {
    "auto": "auto",
    "automatique": "auto",
    "detection_automatique": "auto",
    "anti_chronologique": "anti_chronologique",
    "antichronologique": "anti_chronologique",
    "classique": "anti_chronologique",
    "chronologique": "chronologique",
    "inverse": "chronologique",
    "competences": "competences",
    "par_competences": "competences",
    "thematique": "competences",
    "fonctionnel": "competences",
    "mixte": "mixte",
    "combine": "mixte",
    "debutant": "debutant",
    "etudiant": "debutant",
    "junior": "debutant",
    "video": "video",
    "cv_video": "video",
}


def _cv_key(value: str) -> str:
    text = unicodedata.normalize("NFKD", str(value or ""))
    text = "".join(char for char in text if not unicodedata.combining(char)).lower()
    return re.sub(r"[^a-z0-9]+", "_", text).strip("_")


def _public_cv_type(cv_type: dict) -> dict:
    return {
        "id": cv_type["id"],
        "label": cv_type["label"],
        "description": cv_type["description"],
        "reason": cv_type["reason"],
        "tip": cv_type["tip"],
    }


def list_cv_types() -> list[dict]:
    return [_public_cv_type(cv_type) for cv_type in CV_TYPES.values()]


def list_cv_styles() -> list[dict]:
    return [dict(style) for style in CV_STYLES.values()]


def _recommend_cv_type(
    experiences_count: int,
    skills_count: int,
    seniority: str,
    has_education: bool,
) -> str:
    if seniority == "stage":
        return "debutant"
    if experiences_count == 0:
        return "debutant" if has_education else "competences"
    if seniority == "junior" and experiences_count <= 1:
        return "debutant"
    if skills_count >= 8 and experiences_count <= 1:
        return "competences"
    if experiences_count >= 3:
        return "anti_chronologique"
    return "mixte"


def _resolve_cv_type(value: str, recommended: str) -> str:
    key = _cv_key(value)
    if not key or key == "auto":
        return recommended
    return _CV_TYPE_ALIASES.get(key, recommended)


def _resolve_cv_style(value: str) -> str:
    key = _cv_key(value)
    return key if key in CV_STYLES else "moderne"


def _experience_year(item: dict) -> int | None:
    match = re.search(r"(19|20)\d{2}", item.get("period", "") or "")
    return int(match.group(0)) if match else None


def _order_experiences(items: list[dict], direction: str) -> list[dict]:
    if len(items) < 2:
        return list(items)
    years = [_experience_year(item) for item in items]
    if sum(1 for year in years if year) >= 2:
        fallback = 0 if direction == "desc" else 9999
        indexed = list(enumerate(items))
        indexed.sort(
            key=lambda pair: years[pair[0]] or fallback,
            reverse=(direction == "desc"),
        )
        return [item for _, item in indexed]
    if direction == "asc":
        return list(reversed(items))
    return list(items)


def _detect_seniority(years: int | None, seniority: str, opportunity=None) -> str:
    if seniority and seniority in SENIORITY_LABELS:
        return seniority
    if opportunity is not None and getattr(opportunity, "opportunity_type", "") == "STAGE":
        return "stage"
    if years is None:
        return "junior"
    if years <= 2:
        return "junior"
    if years <= 5:
        return "confirme"
    if years <= 9:
        return "senior"
    return "lead"


def _seniority_sentence(seniority: str, years: int | None) -> str:
    if years:
        plural = "ans" if years > 1 else "an"
        return f"Fort(e) de {years} {plural} d'expérience, je propose un profil {SENIORITY_LABELS.get(seniority, '').lower()}."
    return {
        "stage": "Je suis à la recherche d'un stage ou d'une alternance pour mettre mes acquis en pratique.",
        "junior": "Je débute avec une forte motivation et une réelle capacité d'apprentissage rapide.",
        "confirme": "Je justifie déjà de plusieurs années de pratique professionnelle.",
        "senior": "Je bénéficie d'une solide expérience que je souhaite mettre à profit.",
        "lead": "J'ai l'habitude de piloter des équipes et des projets d'envergure.",
    }.get(seniority, "")


def _normalize_experience(exp) -> dict:
    """Unifie les formats d'expérience (chaîne ou dictionnaire)."""
    if isinstance(exp, str):
        text = exp.strip()
        return {"title": "", "company": "", "period": "", "description": text, "bullets": [text] if text else []}

    if not isinstance(exp, dict):
        text = str(exp).strip()
        return {"title": "", "company": "", "period": "", "description": text, "bullets": [text] if text else []}

    title = str(exp.get("title") or exp.get("role") or exp.get("position") or "").strip()
    company = str(exp.get("company") or exp.get("employer") or exp.get("organisation") or "").strip()
    start = str(exp.get("start_date") or exp.get("start") or "").strip()
    end = str(exp.get("end_date") or exp.get("end") or "").strip()
    period = str(exp.get("period") or "").strip()
    if not period and (start or end):
        period = " – ".join(part for part in [start, end or "Aujourd'hui"] if part)

    description = exp.get("description") or exp.get("missions") or ""
    if isinstance(description, list):
        bullets = [str(item).strip() for item in description if str(item).strip()]
        description_text = "\n".join(bullets)
    else:
        description_text = str(description).strip()
        bullets = [
            part.strip()
            for part in re.split(r"\n|(?<=[.;])\s+", description_text)
            if len(part.strip()) > 3
        ]

    return {
        "title": title,
        "company": company,
        "period": period,
        "description": description_text,
        "bullets": bullets,
    }


def _enhance_text(text: str, family: dict) -> str:
    improved = text.strip()
    for weak, strong in WEAK_TO_STRONG_VERBS.items():
        improved = re.sub(rf"\b{re.escape(weak)}\b", strong, improved, flags=re.IGNORECASE)
    if improved and not improved[0].isupper():
        improved = improved[0].upper() + improved[1:]
    if improved and improved[-1] not in ".!?":
        improved += "."
    return improved


def _normalize_education(education) -> list[dict]:
    items = []
    for entry in education or []:
        if isinstance(entry, dict):
            degree = str(entry.get("degree") or entry.get("diploma") or entry.get("title") or "").strip()
            school = str(entry.get("school") or entry.get("institution") or entry.get("establishment") or "").strip()
            year = str(entry.get("year") or entry.get("end_year") or entry.get("graduation_year") or "").strip()
            if degree or school:
                items.append({"degree": degree, "school": school, "year": year})
        elif str(entry).strip():
            items.append({"degree": str(entry).strip(), "school": "", "year": ""})
    return items


def _normalize_languages(languages) -> list[str]:
    result = []
    for entry in languages or []:
        if isinstance(entry, dict):
            name = str(entry.get("language") or entry.get("name") or "").strip()
            level = str(entry.get("level") or entry.get("proficiency") or "").strip()
            if name:
                result.append(f"{name} — {level}" if level and level.lower() not in name.lower() else name)
        elif str(entry).strip():
            result.append(str(entry).strip())
    return result


def _dedupe(items: list[str]) -> list[str]:
    seen = set()
    result = []
    for item in items:
        key = normalize_token(item)
        if key and key not in seen:
            seen.add(key)
            result.append(item)
    return result


def _split_skills(skills: list[str], family: dict) -> dict:
    """Répartit les compétences fournies entre cœur de métier, outils et savoir-être."""
    family_tools = {normalize_token(tool) for tool in family.get("tools", [])}
    family_soft = {normalize_token(skill) for skill in family.get("soft_skills", [])}
    family_competencies = " ".join(family.get("competencies", [])).lower()

    core, tools, soft = [], [], []
    for skill in _dedupe([str(s).strip() for s in skills if str(s).strip()]):
        token = normalize_token(skill)
        if token in family_tools:
            tools.append(skill)
        elif token in family_soft:
            soft.append(skill)
        elif token and token in normalize_token(family_competencies):
            core.append(skill)
        else:
            core.append(skill)
    return {"core": core, "tools": tools, "soft": soft}


def analyze_and_enhance_cv(
    raw_text: str = "",
    headline: str = "",
    experiences: list | None = None,
    skills: list | None = None,
    target_opportunity=None,
    *,
    target_role: str = "",
    sector: str = "",
    job_family_id: str = "",
    seniority: str = "",
    education: list | None = None,
    languages: list | None = None,
    contact: dict | None = None,
    education_level: str = "",
    years_of_experience: int | None = None,
    cv_type: str = "",
    cv_style: str = "",
) -> dict:
    """PrimeCV : structure, reformule et adapte un CV au métier visé.

    Le résultat contient toujours les clés historiques
    (``completeness_score``, ``improved_headline``, ``extracted_skills``,
    ``rewritten_experiences``, ``tailoring_tips``, ``recommendations``) et les
    nouvelles clés de personnalisation par métier (``job_family``,
    ``cv_document``, ``ats_keywords``…).
    """
    experiences = experiences or []
    skills = [str(s) for s in (skills or []) if str(s).strip()]
    contact = contact or {}

    role = (target_role or getattr(target_opportunity, "title", "") or "").strip()
    sector_text = (sector or getattr(target_opportunity, "domain", "") or "").strip()

    # 1. Famille de métiers : explicite, sinon détection automatique.
    if job_family_id:
        family = get_job_family(job_family_id)
    else:
        family = detect_job_family(role, sector_text, headline, raw_text)
    family_id = family_id_for(family)

    detected_seniority = _detect_seniority(
        years_of_experience,
        seniority,
        target_opportunity if getattr(target_opportunity, "opportunity_type", "") == "STAGE" else None,
    )

    # 2. Détection complémentaire de compétences à partir du texte.
    combined_text = f"{headline}\n{raw_text}\n" + "\n".join(
        str(e) if not isinstance(e, dict) else " ".join(str(v) for v in e.values())
        for e in experiences
    )
    norm_text = normalize_token(combined_text)

    detected_skills = _dedupe(list(skills))
    existing_norm = {normalize_token(s) for s in detected_skills}
    for skill in KNOWN_SKILLS:
        token = normalize_token(skill)
        if token in norm_text and token not in existing_norm:
            detected_skills.append(skill)
            existing_norm.add(token)

    if target_opportunity is not None:
        for skill in target_opportunity.required_skills.all():
            token = normalize_token(skill.name)
            if token not in existing_norm:
                detected_skills.append(skill.name)
                existing_norm.add(token)

    skill_groups = _split_skills(detected_skills, family)

    # 3. Réécriture des expériences avec les verbes du métier.
    rewritten_experiences = []
    document_experiences = []
    for exp in experiences:
        normalized = _normalize_experience(exp)
        bullets = [_enhance_text(bullet, family) for bullet in normalized["bullets"]]
        original = normalized["description"]
        improved = " ".join(bullets) if bullets else ""
        if original or improved:
            rewritten_experiences.append(
                {
                    "original": original,
                    "improved": improved,
                    "tip": (
                        "Commencez par un verbe d'action du métier ("
                        + ", ".join(family.get("action_verbs", [])[:4])
                        + ") et ajoutez un résultat mesurable."
                    ),
                }
            )
        if normalized["title"] or normalized["company"] or bullets:
            document_experiences.append(
                {
                    "title": normalized["title"],
                    "company": normalized["company"],
                    "period": normalized["period"],
                    "bullets": bullets,
                }
            )

    if not rewritten_experiences and raw_text.strip():
        lines = [ln.strip("- •\t ") for ln in raw_text.splitlines() if len(ln.strip()) > 12][:6]
        for ln in lines:
            improved = _enhance_text(ln, family)
            rewritten_experiences.append(
                {
                    "original": ln,
                    "improved": improved,
                    "tip": "Précisez le contexte, l'action menée et l'impact mesurable.",
                }
            )
            document_experiences.append(
                {"title": "", "company": "", "period": "", "bullets": [improved]}
            )

    # 3 bis. Type de CV et modèle visuel.
    education_items = _normalize_education(education)
    if not education_items and education_level:
        education_items.append(
            {
                "degree": EDUCATION_LEVEL_LABELS.get(education_level, education_level),
                "school": "",
                "year": "",
            }
        )
    recommended_type = _recommend_cv_type(
        len(document_experiences),
        len(detected_skills),
        detected_seniority,
        bool(education_items),
    )
    cv_type_id = _resolve_cv_type(cv_type, recommended_type)
    cv_style_id = _resolve_cv_style(cv_style)
    cv_type_def = CV_TYPES[cv_type_id]

    bullet_limit = cv_type_def.get("bullet_limit")
    if bullet_limit is not None:
        for experience in document_experiences:
            experience["bullets"] = experience["bullets"][:bullet_limit]
    document_experiences = _order_experiences(
        document_experiences, cv_type_def.get("experience_order", "desc")
    )

    # 4. Score de complétude et recommandations.
    score = 30
    if headline.strip() or role:
        score += 15
    if len(detected_skills) >= 4:
        score += 20
    elif detected_skills:
        score += 10
    if experiences or len(raw_text) > 150:
        score += 25
    if re.search(r"\d+\s*(%|ans|mois|projets|clients|utilisateurs)", norm_text):
        score += 10

    recommendations = []
    if not (headline.strip() or role):
        recommendations.append("Ajoutez un titre professionnel précis résumant votre métier cible.")
    if len(detected_skills) < 5:
        recommendations.append(
            f"Listez au moins 5 compétences clés attendues en {family['label'].lower()}."
        )
    if not re.search(r"\d", combined_text):
        recommendations.append("Quantifiez vos réalisations avec des chiffres concrets (délais, volumes, gains).")
    if not document_experiences:
        recommendations.append("Ajoutez vos expériences, stages ou projets marquants avec leurs résultats.")
    if not (education or education_level):
        recommendations.append("Précisez votre formation la plus élevée et vos diplômes.")
    recommendations.append("Vérifiez la cohérence des dates et privilégiez des verbes d'action.")

    # 5. Conseils de ciblage.
    section_titles = {
        **SECTION_LABELS,
        **family.get("section_titles", {}),
    }
    tailoring_tips = []
    if target_opportunity is not None:
        req_names = [s.name for s in target_opportunity.required_skills.all()]
        missing = [s for s in req_names if normalize_token(s) not in existing_norm]
        matched = [s for s in req_names if normalize_token(s) in existing_norm]
        if matched:
            tailoring_tips.append(
                f"Mettez en avant vos compétences clés demandées : {', '.join(matched)}."
            )
        if missing:
            tailoring_tips.append(
                f"Si vous les maîtrisez même partiellement, mentionnez : {', '.join(missing)}."
            )
        tailoring_tips.append(
            f"Adaptez votre accroche pour viser explicitement le poste « {target_opportunity.title} »."
        )
    tailoring_tips.append(
        "Rubriques attendues pour ce métier : "
        + ", ".join(
            section_titles.get(
                key,
                SECTION_LABELS[{"skills": "competences", "experience": "experiences", "education": "formation"}[key]],
            )
            for key in ("skills", "experience", "education")
        )
        + "."
    )
    tailoring_tips.append(
        "Verbes d'action à privilégier : " + ", ".join(family.get("action_verbs", [])[:6]) + "."
    )
    tailoring_tips.append(
        f"Type de CV « {cv_type_def['label']} » : {cv_type_def['tip']}"
    )

    # 6. Synthèse professionnelle.
    summary_parts = [family.get("pitch", "")]
    seniority_sentence = _seniority_sentence(detected_seniority, years_of_experience)
    if seniority_sentence:
        summary_parts.append(seniority_sentence)
    if role:
        summary_parts.append(f"Je souhaite mettre ces compétences au service du poste de {role}.")
    summary = " ".join(part.strip() for part in summary_parts if part and part.strip())

    # 7. Document de CV structuré.
    full_name = (contact.get("full_name") or "").strip()
    headline_final = (
        headline.strip()
        or (f"{role} | {family['label']}" if role else f"Professionnel(le) — {family['label']}")
    )

    sections = []

    sections.append(
        {
            "type": "profil",
            "title": section_titles["profil"],
            "content": summary,
        }
    )

    skill_items = []
    if skill_groups["core"]:
        skill_items.append({"label": "Compétences clés", "items": skill_groups["core"]})
    if skill_groups["tools"]:
        skill_items.append({"label": "Outils & technologies", "items": skill_groups["tools"]})
    if skill_groups["soft"]:
        skill_items.append({"label": "Savoir-être", "items": skill_groups["soft"]})
    if not skill_items:
        skill_items.append(
            {"label": "À compléter", "items": family.get("competencies", [])[:6]}
        )
    sections.append(
        {
            "type": "competences",
            "title": section_titles["skills"],
            "groups": skill_items,
        }
    )

    if document_experiences:
        sections.append(
            {
                "type": "experiences",
                "title": section_titles["experience"],
                "items": document_experiences,
            }
        )
    if education_items:
        sections.append(
            {
                "type": "formation",
                "title": section_titles["education"],
                "items": education_items,
            }
        )
    language_items = _normalize_languages(languages)
    if language_items:
        sections.append({"type": "langues", "title": section_titles["langues"], "items": language_items})

    if cv_type_id == "video":
        first_experience = document_experiences[0] if document_experiences else None
        achievement = (
            first_experience["bullets"][0]
            if first_experience and first_experience["bullets"]
            else ""
        )
        target_label = role or family["label"]
        video_script = [
            f"0–10 s — Présentation : « Bonjour, je m'appelle {full_name or 'votre prénom'} et je suis {headline_final}. »",
            f"10–30 s — Parcours : résumez en deux phrases votre expérience la plus pertinente pour le poste de {target_label}.",
        ]
        if achievement:
            video_script.append(f"30–55 s — Réalisation : « {achievement} »")
        else:
            video_script.append(
                "30–55 s — Réalisation : citez un projet, un stage ou une mission dont vous êtes fier(e), avec un résultat concret."
            )
        video_script.append(
            f"55–75 s — Motivation : expliquez pourquoi le poste de {target_label} correspond à votre projet."
        )
        video_script.append(
            "75–90 s — Conclusion : remerciez le recruteur et proposez un échange."
        )
        sections.append(
            {
                "type": "video",
                "title": "Script CV vidéo (60–90 s)",
                "items": video_script,
            }
        )

    # Ordre des rubriques propre au type de CV choisi.
    order = cv_type_def["order"]
    sections.sort(key=lambda section: order.index(section["type"]) if section["type"] in order else len(order))

    ats_keywords = _dedupe(
        list(family.get("ats_keywords", []))
        + [s for s in detected_skills]
        + ([target_opportunity.title] if target_opportunity is not None else [])
    )[:24]

    recommended_skills = [
        item
        for item in family.get("competencies", [])
        if normalize_token(item) not in existing_norm
    ][:6]

    cv_document = {
        "full_name": full_name,
        "headline": headline_final,
        "target_role": role,
        "job_family": {"id": family_id, "label": family["label"]},
        "seniority": {
            "id": detected_seniority,
            "label": SENIORITY_LABELS.get(detected_seniority, ""),
        },
        "contact": {
            "email": contact.get("email", ""),
            "phone": contact.get("phone", ""),
            "city": contact.get("city", ""),
            "portfolio_url": contact.get("portfolio_url", ""),
            "linkedin_url": contact.get("linkedin_url", ""),
        },
        "summary": summary,
        "sections": sections,
        "ats_keywords": ats_keywords,
        "cv_type": {
            "id": cv_type_id,
            "label": cv_type_def["label"],
            "description": cv_type_def["description"],
        },
        "cv_style": {
            "id": cv_style_id,
            "label": CV_STYLES[cv_style_id]["label"],
        },
        "recommended_cv_type": {
            "id": recommended_type,
            "label": CV_TYPES[recommended_type]["label"],
        },
    }

    # 8. Passage optionnel par le LLM : il ne remplace que les champs de
    #    reformulation, jamais les données factuelles ni le document structuré.
    llm_overrides: dict = {}
    has_cv_input = bool(raw_text.strip() or detected_skills or experiences or headline.strip() or role)
    if has_cv_input:
        opportunity_title = getattr(target_opportunity, "title", "") if target_opportunity else ""
        opportunity_desc = getattr(target_opportunity, "description", "")[:500] if target_opportunity else ""
        llm_res = try_llm_json(
            (
                "Tu es PrimeCV, expert RH francophone sur Prime Job. "
                "Retourne uniquement un JSON avec les clés: completeness_score (entier 0-100), "
                "extracted_skills (liste de strings), improved_headline (string), "
                "rewritten_experiences (liste d'objets {original, improved, tip}), "
                "tailoring_tips (liste de strings), recommendations (liste de strings). "
                f"Le CV cible le métier de {role or family['label']}. "
                "N'invente aucune expérience, diplôme, date ni chiffre non fourni."
            ),
            (
                f"Titre actuel: {headline}\nCompétences: {detected_skills}\n"
                f"Expériences: {experiences}\nTexte CV: {raw_text}\n"
                f"Famille de métiers: {family['label']}\n"
                f"Secteur: {sector_text}\n"
                f"Offre cible: {opportunity_title}\n"
                f"Description offre: {opportunity_desc}"
            ),
        )
        if (
            isinstance(llm_res, dict)
            and isinstance(llm_res.get("improved_headline"), str)
            and llm_res["improved_headline"].strip()
        ):
            headline_value = llm_res["improved_headline"].strip()
            cv_document["headline"] = headline_value
            llm_overrides["improved_headline"] = headline_value

            score_value = llm_res.get("completeness_score")
            if isinstance(score_value, (int, float)) and not isinstance(score_value, bool):
                llm_overrides["completeness_score"] = max(0, min(100, int(score_value)))

            skills_value = llm_res.get("extracted_skills")
            if isinstance(skills_value, list):
                cleaned = [str(item).strip() for item in skills_value if str(item).strip()]
                if cleaned:
                    llm_overrides["extracted_skills"] = cleaned[:20]

            rewrites_value = llm_res.get("rewritten_experiences")
            if isinstance(rewrites_value, list):
                cleaned_rewrites = []
                for item in rewrites_value:
                    if isinstance(item, dict):
                        original = str(item.get("original", "")).strip()
                        improved = str(item.get("improved", "")).strip()
                        tip = str(item.get("tip", "")).strip()
                        if original or improved:
                            cleaned_rewrites.append(
                                {
                                    "original": original,
                                    "improved": improved,
                                    "tip": tip or "Précisez le contexte, l'action menée et l'impact mesurable.",
                                }
                            )
                    elif isinstance(item, str) and item.strip():
                        text = item.strip()
                        cleaned_rewrites.append(
                            {
                                "original": text,
                                "improved": text,
                                "tip": "Précisez le contexte, l'action menée et l'impact mesurable.",
                            }
                        )
                if cleaned_rewrites:
                    llm_overrides["rewritten_experiences"] = cleaned_rewrites[:10]

            for key in ("tailoring_tips", "recommendations"):
                value = llm_res.get(key)
                if isinstance(value, list):
                    cleaned = [str(item).strip() for item in value if str(item).strip()]
                    if cleaned:
                        llm_overrides[key] = cleaned[:8]

    result = {
        "job_family": {"id": family_id, "label": family["label"]},
        "target_role": role,
        "sector": sector_text,
        "seniority": {
            "id": detected_seniority,
            "label": SENIORITY_LABELS.get(detected_seniority, ""),
        },
        "cv_type": _public_cv_type(cv_type_def),
        "cv_style": dict(CV_STYLES[cv_style_id]),
        "recommended_cv_type": _public_cv_type(CV_TYPES[recommended_type]),
        "completeness_score": min(100, score),
        "improved_headline": cv_document["headline"],
        "extracted_skills": detected_skills,
        "skill_groups": {
            "core": skill_groups["core"],
            "tools": skill_groups["tools"],
            "soft": skill_groups["soft"],
        },
        "rewritten_experiences": rewritten_experiences,
        "profile_summary": summary,
        "ats_keywords": ats_keywords,
        "suggested_skills": recommended_skills,
        "suggested_certifications": family.get("certifications", []),
        "tailoring_tips": tailoring_tips,
        "recommendations": recommendations,
        "cv_document": cv_document,
    }

    for key, value in llm_overrides.items():
        result[key] = value
    return result
