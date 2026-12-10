import re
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


def analyze_and_enhance_cv(
    raw_text: str = "",
    headline: str = "",
    experiences: list | None = None,
    skills: list | None = None,
    target_opportunity=None,
) -> dict:
    """PrimeCV : structure, reformule et adapte un CV (avec LLM optionnel ou moteur local)."""
    experiences = experiences or []
    skills = skills or []

    if target_opportunity is not None:
        llm_res = try_llm_json(
            "Tu es PrimeCV, expert RH francophone. Retourne un JSON avec keys: completeness_score, extracted_skills, improved_headline, rewritten_experiences, tailoring_tips, recommendations.",
            f"Titre actuel: {headline}\nCompétences: {skills}\nExpériences: {experiences}\nTexte CV: {raw_text}\nOffre cible: {target_opportunity.title} ({target_opportunity.description[:500]})",
        )
        if llm_res:
            return llm_res

    combined_text = f"{headline}\n{raw_text}\n" + "\n".join(str(e) for e in experiences)
    norm_text = normalize_token(combined_text)

    detected_skills = list(skills)
    existing_norm = {normalize_token(s) for s in detected_skills}
    for skill in KNOWN_SKILLS:
        if normalize_token(skill) in norm_text and normalize_token(skill) not in existing_norm:
            detected_skills.append(skill)
            existing_norm.add(normalize_token(skill))

    rewritten_experiences = []
    for exp in experiences:
        text = exp.get("description", str(exp)) if isinstance(exp, dict) else str(exp)
        improved = text.strip()
        for weak, strong in WEAK_TO_STRONG_VERBS.items():
            pattern = re.compile(rf"\b{re.escape(weak)}\b", re.IGNORECASE)
            improved = pattern.sub(strong, improved)
        if improved and not improved.endswith("."):
            improved += "."
        rewritten_experiences.append(
            {
                "original": text,
                "improved": improved,
                "tip": "Ajoutez un résultat chiffré (ex. +25 % de rapidité, 12 projets livrés).",
            }
        )

    if not rewritten_experiences and raw_text.strip():
        lines = [ln.strip("- •\t ") for ln in raw_text.splitlines() if len(ln.strip()) > 12][:5]
        for ln in lines:
            improved = ln
            for weak, strong in WEAK_TO_STRONG_VERBS.items():
                improved = re.compile(rf"\b{re.escape(weak)}\b", re.IGNORECASE).sub(strong, improved)
            rewritten_experiences.append(
                {
                    "original": ln,
                    "improved": improved,
                    "tip": "Précisez le contexte, l'action menée et l'impact mesurable.",
                }
            )

    score = 30
    if headline.strip():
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
    if not headline.strip():
        recommendations.append("Ajoutez un titre professionnel précis résumant votre métier cible.")
    if len(detected_skills) < 5:
        recommendations.append("Listez au moins 5 compétences techniques et transversales clés.")
    if not re.search(r"\d", combined_text):
        recommendations.append("Quantifiez vos réalisations avec des chiffres concrets (délais, volumes, gains).")
    recommendations.append("Vérifiez la cohérence des dates et privilégiez des verbes d'action.")

    tailoring_tips = []
    if target_opportunity is not None:
        req_names = [s.name for s in target_opportunity.required_skills.all()]
        missing = [s for s in req_names if normalize_token(s) not in existing_norm]
        matched = [s for s in req_names if normalize_token(s) in existing_norm]
        if matched:
            tailoring_tips.append(f"Mettez en avant vos compétences clés demandées : {', '.join(matched)}.")
        if missing:
            tailoring_tips.append(f"Si vous les maîtrisez même partiellement, mentionnez : {', '.join(missing)}.")
        tailoring_tips.append(
            f"Adaptez votre accroche pour viser explicitement le poste « {target_opportunity.title} »."
        )

    return {
        "completeness_score": min(100, score),
        "improved_headline": headline.strip() or (
            f"Professionnel(le) spécialisé(e) en {', '.join(detected_skills[:3])}"
            if detected_skills
            else "Profil professionnel orienté résultats"
        ),
        "extracted_skills": detected_skills,
        "rewritten_experiences": rewritten_experiences,
        "tailoring_tips": tailoring_tips,
        "recommendations": recommendations,
    }
