import re
from .llm_adapter import try_llm_json


def generate_interview_questions(role_title: str, opportunity=None, level: str = "junior") -> dict:
    """PrimeInterview : génère des questions ciblées selon le métier et le niveau."""
    skills = []
    if opportunity is not None:
        role_title = opportunity.title
        skills = [s.name for s in opportunity.required_skills.all()]
        level = opportunity.experience_level

    llm_res = try_llm_json(
        "Tu es PrimeInterview, coach d'entretien. Génère un JSON avec keys: target_role, level, questions (liste d'objets {id, category, question, expected_points}).",
        f"Poste: {role_title}, Niveau: {level}, Compétences: {skills}",
    )
    if llm_res and "questions" in llm_res:
        return llm_res

    skills_label = ", ".join(skills[:3]) if skills else "votre domaine principal"
    questions = [
        {
            "id": 1,
            "category": "Présentation & Motivation",
            "question": f"Pouvez-vous présenter votre parcours et expliquer ce qui vous motive pour le poste de {role_title} ?",
            "expected_points": [
                "Résumé clair et structuré du parcours",
                "Lien direct avec les missions du poste",
                "Motivation concrète et cohérente",
            ],
        },
        {
            "id": 2,
            "category": "Compétences techniques",
            "question": f"Décrivez un projet concret où vous avez utilisé {skills_label}. Quels choix techniques ou méthodologiques avez-vous faits ?",
            "expected_points": [
                "Contexte et objectif du projet",
                "Justification des choix techniques",
                "Résultat obtenu ou leçon apprise",
            ],
        },
        {
            "id": 3,
            "category": "Mise en situation (STAR)",
            "question": "Racontez une situation difficile ou un blocage imprévu dans un travail d'équipe. Comment l'avez-vous résolu ?",
            "expected_points": [
                "Situation et Tâche clairement posées",
                "Action personnelle concrète",
                "Résultat positif et recul critique",
            ],
        },
        {
            "id": 4,
            "category": "Qualité & Organisation",
            "question": f"Pour réussir en tant que {role_title} (niveau {level}), comment organisez-vous vos priorités et vérifiez-vous la qualité de votre travail ?",
            "expected_points": [
                "Méthode de priorisation",
                "Contrôle qualité / tests / relecture",
                "Respect des délais",
            ],
        },
    ]

    return {
        "target_role": role_title,
        "level": level,
        "skills_focus": skills,
        "questions": questions,
    }


def evaluate_interview_answer(question: str, answer: str, expected_points: list | None = None) -> dict:
    """PrimeInterview : évalue une réponse selon des critères explicites."""
    expected_points = expected_points or []
    clean_answer = (answer or "").strip()
    words = re.findall(r"\w+", clean_answer)
    word_count = len(words)

    clarity_score = 90 if 35 <= word_count <= 220 else (65 if word_count >= 15 else 30)
    structure_cues = ["contexte", "objectif", "ensuite", "d'abord", "résultat", "donc", "parce que", "afin de", "mesure"]
    has_structure = sum(1 for cue in structure_cues if cue in clean_answer.lower())
    star_score = min(100, 40 + has_structure * 20)

    has_metrics = bool(re.search(r"\d+", clean_answer))
    impact_score = 90 if has_metrics else 55

    relevance_score = 75 if word_count >= 25 else 40
    overall = round((clarity_score + star_score + impact_score + relevance_score) / 4)

    feedback = []
    if word_count < 25:
        feedback.append("Développez davantage votre réponse (visez 60 à 150 mots structurés).")
    else:
        feedback.append("Longueur adaptée pour une réponse orale claire et synthétique.")

    if has_structure < 2:
        feedback.append("Structurez selon la méthode STAR : Situation, Tâche, Action, Résultat.")
    else:
        feedback.append("Bonne progression logique dans votre explication.")

    if not has_metrics:
        feedback.append("Ajoutez un résultat chiffré ou concret pour renforcer votre crédibilité.")
    else:
        feedback.append("Bon réflexe d'appuyer votre propos par des éléments factuels/chiffrés.")

    return {
        "overall_score": overall,
        "criteria": {
            "clarte": clarity_score,
            "structure_star": star_score,
            "impact_concret": impact_score,
            "pertinence": relevance_score,
        },
        "word_count": word_count,
        "feedback": feedback,
        "expected_points": expected_points,
    }
