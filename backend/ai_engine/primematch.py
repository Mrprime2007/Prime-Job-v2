import re
import unicodedata

SKILL_SYNONYMS = {
    "js": "javascript",
    "ts": "typescript",
    "py": "python",
    "reactjs": "react",
    "react.js": "react",
    "nextjs": "next.js",
    "nodejs": "node.js",
    "drf": "django rest framework",
    "postgres": "postgresql",
    "pg": "postgresql",
    "html5": "html",
    "css3": "css",
    "ml": "machine learning",
    "ia": "intelligence artificielle",
    "ai": "intelligence artificielle",
    "ui/ux": "ux design",
    "compta": "comptabilite",
    "rh": "ressources humaines",
}

DEFAULT_WEIGHTS = {
    "skills": 0.70,
    "experience": 0.20,
    "location": 0.10,
}


def normalize_token(value: str) -> str:
    text = unicodedata.normalize("NFKD", value or "").encode("ascii", "ignore").decode("ascii")
    text = re.sub(r"\s+", " ", text.strip().lower())
    return SKILL_SYNONYMS.get(text, text)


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


def compute_match_score(candidate_profile, opportunity) -> dict:
    """
    Calcule le score indicatif de compatibilité PrimeMatch entre un candidat et une opportunité.
    Pondération par défaut : 70 % compétences, 20 % expérience, 10 % localisation.
    """
    weights = get_primematch_weights()

    candidate_skills_raw = [s.name for s in candidate_profile.skills.all()]
    candidate_skills_norm = {normalize_token(s): s for s in candidate_skills_raw}

    required_skills_raw = [s.name for s in opportunity.required_skills.all()]
    required_skills_norm = {normalize_token(s): s for s in required_skills_raw}

    matched_skills = []
    missing_skills = []

    if required_skills_norm:
        for norm, original in required_skills_norm.items():
            if norm in candidate_skills_norm:
                matched_skills.append(original)
            else:
                missing_skills.append(original)
        skills_ratio = len(matched_skills) / len(required_skills_norm)
    else:
        # Fallback sur les mots-clés de la description/titre si aucune compétence taggée
        opp_text = normalize_token(f"{opportunity.title} {opportunity.domain} {opportunity.description}")
        hits = [orig for norm, orig in candidate_skills_norm.items() if norm and norm in opp_text]
        matched_skills = hits
        skills_ratio = min(1.0, len(hits) / 3.0) if candidate_skills_norm else 0.5

    skills_score = round(skills_ratio * 100, 1)

    # Expérience (20 %)
    cand_years = getattr(candidate_profile, "years_of_experience", 0) or 0
    req_years = getattr(opportunity, "min_experience_years", 0) or 0
    if req_years == 0:
        experience_score = 100.0
    elif cand_years >= req_years:
        experience_score = 100.0
    else:
        experience_score = round(max(20.0, (cand_years / req_years) * 100), 1)

    # Localisation (10 %)
    opp_city = normalize_token(getattr(opportunity, "location_city", ""))
    work_mode = getattr(opportunity, "work_mode", "")
    cand_city = normalize_token(getattr(candidate_profile.user, "city", ""))
    desired_cities = [normalize_token(c) for c in (candidate_profile.desired_locations or [])]

    if work_mode == "teletravail":
        location_score = 100.0
    elif opp_city and (opp_city == cand_city or opp_city in desired_cities):
        location_score = 100.0
    elif work_mode == "hybride":
        location_score = 65.0
    elif not desired_cities and not cand_city:
        location_score = 60.0
    else:
        location_score = 25.0

    total_score = round(
        skills_score * weights["skills"]
        + experience_score * weights["experience"]
        + location_score * weights["location"],
        1,
    )

    if total_score >= 80:
        verdict = "Très forte compatibilité"
    elif total_score >= 60:
        verdict = "Bonne compatibilité"
    elif total_score >= 40:
        verdict = "Compatibilité modérée"
    else:
        verdict = "Compatibilité faible — compétences complémentaires requises"

    return {
        "total_score": total_score,
        "verdict": verdict,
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
        "matched_skills": matched_skills,
        "missing_skills": missing_skills,
        "note": "Score indicatif d'aide à la décision ; il ne remplace pas l'évaluation humaine.",
    }
