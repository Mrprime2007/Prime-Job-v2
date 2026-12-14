from collections import Counter

from opportunities.models import Opportunity
from .llm_adapter import try_llm_json
from .primematch import normalize_token

CAREER_TRACKS = [
    {
        "title": "Développeur Full-Stack Python / Next.js",
        "domain": "Informatique & Logiciel",
        "core_skills": ["Python", "Django", "React", "Next.js", "TypeScript", "PostgreSQL", "Docker"],
        "next_steps": [
            "Maîtriser les API REST sécurisées (JWT, permissions, tests unitaires).",
            "Déployer un projet complet avec Docker Compose et PostgreSQL.",
        ],
    },
    {
        "title": "Analyste Data & Business Intelligence",
        "domain": "Data & Analytics",
        "core_skills": ["Python", "SQL", "PostgreSQL", "Power BI", "Excel", "Machine Learning"],
        "next_steps": [
            "Construire des tableaux de bord décisionnels interactifs.",
            "Approfondir l'analyse statistique et l'optimisation de requêtes SQL.",
        ],
    },
    {
        "title": "Chef de Projet Digital & Produit",
        "domain": "Gestion de projet & Produit",
        "core_skills": ["Gestion de projet", "Communication", "Figma", "Marketing digital", "Excel"],
        "next_steps": [
            "Structurer des roadmaps agiles et rédiger des spécifications fonctionnelles.",
            "Suivre les indicateurs de performance (KPI) et la satisfaction utilisateur.",
        ],
    },
    {
        "title": "Comptable & Contrôleur de Gestion",
        "domain": "Finance & Comptabilité",
        "core_skills": ["Comptabilité", "Excel", "Power BI", "Gestion de projet", "Français"],
        "next_steps": [
            "Maîtriser les normes OHADA et le reporting financier automatisé.",
            "Développer l'automatisation des états financiers sur Excel / BI.",
        ],
    },
]


def _career_ai_coach(
    candidate_skills: list[str], goal: str, tracks: list[dict], priority_skills: list[str]
) -> dict | None:
    """Enrichissement Gemini optionnel : conseil et plan d'action personnalisés."""
    tracks_text = "\n".join(
        f"- {t['title']} ({t['affinity_percent']} % affinité) : à développer {', '.join(t['skills_to_develop'][:4]) or 'rien'}"
        for t in tracks[:3]
    )
    llm = try_llm_json(
        "Tu es PrimeCareer, coach d'orientation sur Prime Job (plateforme emploi/stages/services au Cameroun et en Afrique). "
        "Retourne uniquement un JSON avec les clés message (string) et action_plan (liste de 3 à 5 conseils courts). "
        "Réponds en français, de façon concrète et bienveillante. Ne invente aucune information sur la personne : "
        "appuie-toi uniquement sur ses compétences, son objectif et les pistes proposées.",
        f"Compétences actuelles : {', '.join(candidate_skills) or 'aucune'}. "
        f"Objectif déclaré : {goal or 'non précisé'}. "
        f"Compétences demandées par le marché : {', '.join(priority_skills) or 'non détectées'}.\n"
        f"Pistes calculées :\n{tracks_text}",
    )
    if not llm:
        return None
    message = str(llm.get("message", "")).strip()
    raw_plan = llm.get("action_plan")
    plan = []
    if isinstance(raw_plan, list):
        plan = [str(item).strip() for item in raw_plan if str(item).strip()][:5]
    if not message and not plan:
        return None
    return {"message": message, "action_plan": plan}


def recommend_career_paths(candidate_profile, goal: str = "") -> dict:
    """PrimeCareer : analyse le profil et les offres du marché pour proposer des parcours d'évolution."""
    cand_skills = [s.name for s in candidate_profile.skills.all()]
    cand_norm = {normalize_token(s) for s in cand_skills}

    # Analyse en direct de la demande sur les offres publiées
    demand_counter = Counter()
    for opp in Opportunity.objects.filter(status=Opportunity.Status.PUBLIEE).prefetch_related("required_skills"):
        for skill in opp.required_skills.all():
            demand_counter[skill.name] += 1

    top_market_skills = [name for name, _ in demand_counter.most_common(10)]
    missing_high_demand = [s for s in top_market_skills if normalize_token(s) not in cand_norm][:5]

    recommended_tracks = []
    goal_norm = normalize_token(goal)
    for track in CAREER_TRACKS:
        track_norm = {normalize_token(s): s for s in track["core_skills"]}
        matched = [orig for n, orig in track_norm.items() if n in cand_norm]
        gaps = [orig for n, orig in track_norm.items() if n not in cand_norm]
        affinity = round((len(matched) / max(1, len(track["core_skills"]))) * 100)
        if goal_norm and (goal_norm in normalize_token(track["title"]) or goal_norm in normalize_token(track["domain"])):
            affinity = min(100, affinity + 20)
        recommended_tracks.append(
            {
                "title": track["title"],
                "domain": track["domain"],
                "affinity_percent": affinity,
                "matched_skills": matched,
                "skills_to_develop": gaps,
                "next_steps": track["next_steps"],
            }
        )

    recommended_tracks.sort(key=lambda t: t["affinity_percent"], reverse=True)

    result = {
        "current_skills": cand_skills,
        "years_of_experience": candidate_profile.years_of_experience,
        "top_market_skills": top_market_skills,
        "priority_skills_to_learn": missing_high_demand,
        "recommended_tracks": recommended_tracks,
    }
    ai_coach = _career_ai_coach(cand_skills, goal, recommended_tracks, missing_high_demand)
    if ai_coach:
        result["ai_coach"] = ai_coach
    return result
