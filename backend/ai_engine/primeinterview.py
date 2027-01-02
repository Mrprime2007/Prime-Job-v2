"""PrimeInterview — préparation d'entretien structurée.

Le module s'appuie sur les bonnes pratiques des entretiens structurés :

- mêmes questions pour tous les candidats d'un même poste ;
- questions comportementales évaluées avec la méthode STAR ;
- points attendus explicites avant la réponse ;
- grille d'évaluation ancrée (0–100) et retour actionnable.

Aucune réponse n'est inventée à la place du candidat : le moteur fournit des
questions, des points d'observation et une évaluation de la réponse rédigée.
"""

import re
import unicodedata

from .job_families import detect_job_family, family_id_for, get_job_family
from .llm_adapter import get_last_llm_meta, try_llm_json


def _normalize(text: str) -> str:
    text = unicodedata.normalize("NFKD", text or "")
    text = "".join(char for char in text if not unicodedata.combining(char))
    return re.sub(r"\s+", " ", text.lower()).strip()


def _has_any(text: str, cues: tuple[str, ...]) -> bool:
    return any(cue in text for cue in cues)


# Points d'observation communs à toutes les questions comportementales.
STAR_CUES = {
    "situation": (
        "contexte", "situation", "lorsque", "quand", "dans mon", "chez",
        "projet", "client", "equipe", "poste precedent", "stage", "mission",
    ),
    "tache": (
        "objectif", "mission", "responsabilite", "je devais", "il fallait",
        "besoin", "tache", "attendu", "probleme a resoudre",
    ),
    "action": (
        "j'ai", "j ai", "nous avons", "mis en place", "developpe", "organise",
        "analyse", "propose", "decide", "coordonne", "realise", "pilote",
        "forme", "automatise", "negocie",
    ),
    "resultat": (
        "resultat", "gain", "augment", "reduit", "economie", "livre", "delai",
        "satisfaction", "succes", "impact", "objectif atteint", "ameliore",
    ),
}

QUESTION_BANK_COMMON = [
    {
        "category": "Présentation & motivation",
        "competency": "Communication",
        "question": "Présentez votre parcours en 2 minutes et expliquez ce qui vous motive pour ce poste.",
        "expected_points": [
            "Parcours résumé et cohérent (formation, expériences clés)",
            "Lien explicite entre le parcours et les missions du poste",
            "Motivation concrète : pourquoi ce métier, cette entreprise",
            "Une réalisation dont vous êtes fier(e), avec un résultat",
        ],
        "star_focus": "Situation + Résultat",
        "follow_up": "Quel élément de votre parcours vous prépare le mieux à ce poste ?",
        "answer_tips": [
            "Présent → passé → futur : qui vous êtes, ce que vous avez fait, ce que vous voulez faire.",
            "Terminez par une phrase qui relie vos compétences au besoin de l'entreprise.",
        ],
        "target_seconds": 120,
        "difficulty": "facile",
    },
    {
        "category": "Motivation & adéquation",
        "competency": "Motivation",
        "question": "Pourquoi ce poste et cette entreprise plutôt qu'un autre ? Que pouvez-vous apporter dès les premières semaines ?",
        "expected_points": [
            "Connaissance de l'entreprise et de ses enjeux",
            "Adéquation entre vos compétences et les besoins du poste",
            "Contribution concrète envisagée à court terme",
            "Motivation réaliste, pas seulement financière",
        ],
        "star_focus": "Tâche + Action",
        "follow_up": "Que feriez-vous durant vos 30 premiers jours ?",
        "answer_tips": [
            "Citez un élément précis de l'entreprise (produit, marché, valeur).",
            "Proposez un premier livrable ou une première action utile.",
        ],
        "target_seconds": 120,
        "difficulty": "moyenne",
    },
    {
        "category": "Travail en équipe",
        "competency": "Collaboration",
        "question": "Racontez une situation où vous avez dû collaborer avec une personne difficile. Comment avez-vous fait avancer le travail ?",
        "expected_points": [
            "Situation et enjeu du désaccord clairement posés",
            "Écoute et reformulation des besoins de l'autre",
            "Action personnelle pour débloquer la situation",
            "Résultat concret et relation préservée",
        ],
        "star_focus": "Situation + Action + Résultat",
        "follow_up": "Que feriez-vous différemment aujourd'hui ?",
        "answer_tips": [
            "Parlez du problème, pas de la personne.",
            "Montrez comment vous avez séparé les faits des interprétations.",
        ],
        "target_seconds": 150,
        "difficulty": "moyenne",
    },
    {
        "category": "Gestion de l'échec",
        "competency": "Apprentissage",
        "question": "Parlez-nous d'un échec ou d'une erreur professionnelle. Qu'avez-vous appris et qu'avez-vous changé ensuite ?",
        "expected_points": [
            "Situation assumée sans fuite ni excès d'auto-critique",
            "Responsabilité personnelle identifiée",
            "Leçon concrète et changement de méthode",
            "Preuve d'un progrès ultérieur",
        ],
        "star_focus": "Situation + Action + Résultat",
        "follow_up": "Comment avez-vous vérifié que le problème ne se reproduirait pas ?",
        "answer_tips": [
            "Choisissez un échec réel, mais pas destructeur pour votre crédibilité.",
            "Concluez sur la règle ou le réflexe que vous appliquez désormais.",
        ],
        "target_seconds": 150,
        "difficulty": "difficile",
    },
    {
        "category": "Gestion de la pression",
        "competency": "Résistance au stress",
        "question": "Décrivez une période où vous aviez plusieurs priorités urgentes. Comment avez-vous décidé quoi faire et tenu les délais ?",
        "expected_points": [
            "Méthode de priorisation explicite (impact, urgence, dépendances)",
            "Communication aux parties prenantes",
            "Actions concrètes et arbitrages assumés",
            "Résultat et enseignements",
        ],
        "star_focus": "Tâche + Action + Résultat",
        "follow_up": "Qu'avez-vous explicitement choisi de ne pas faire ?",
        "answer_tips": [
            "Montrez que vous avez dit non ou négocié un délai, si nécessaire.",
            "Appuyez-vous sur un outil simple : liste, matrice urgence/importance, jalons.",
        ],
        "target_seconds": 150,
        "difficulty": "moyenne",
    },
    {
        "category": "Initiative & amélioration",
        "competency": "Proactivité",
        "question": "Donnez un exemple d'amélioration que vous avez proposée et mise en place sans qu'on vous le demande.",
        "expected_points": [
            "Problème repéré et analysé",
            "Solution proposée, testée puis mesurée",
            "Adhésion des collègues ou du responsable obtenue",
            "Gain concret pour l'équipe ou le client",
        ],
        "star_focus": "Situation + Action + Résultat",
        "follow_up": "Quel a été l'impact mesuré de cette amélioration ?",
        "answer_tips": [
            "Chiffrez le gain : temps, coût, qualité, satisfaction.",
            "Précisez comment vous avez embarqué les autres.",
        ],
        "target_seconds": 150,
        "difficulty": "moyenne",
    },
    {
        "category": "Organisation",
        "competency": "Rigor",
        "question": "Comment organisez-vous votre travail au quotidien et comment vérifiez-vous la qualité avant de livrer ?",
        "expected_points": [
            "Méthode de planification et de priorisation",
            "Points de contrôle qualité (relecture, tests, pairs)",
            "Gestion des imprévus et communication",
            "Exemple concret de livrable réussi",
        ],
        "star_focus": "Tâche + Action",
        "follow_up": "Quel outil utilisez-vous pour suivre vos tâches ?",
        "answer_tips": [
            "Décrivez une routine simple et tenable, pas une méthode parfaite.",
            "Mentionnez une erreur évitée grâce à votre contrôle qualité.",
        ],
        "target_seconds": 120,
        "difficulty": "facile",
    },
    {
        "category": "Prétentions & clôture",
        "competency": "Négociation",
        "question": "Quelles sont vos attentes salariales, et quelles questions souhaitez-vous nous poser ?",
        "expected_points": [
            "Fourchette réaliste et argumentée par la valeur et le marché",
            "Ouverture à discuter du package global (avantages, évolution)",
            "Questions pertinentes sur l'équipe, les missions et les priorités",
            "Ton professionnel et collaboratif",
        ],
        "star_focus": "Argumentation",
        "follow_up": "Qu'est-ce qui compte le plus pour vous dans une proposition : le salaire, l'évolution ou l'équilibre ?",
        "answer_tips": [
            "Annoncez une fourchette, pas un chiffre unique.",
            "Préparez 2 questions sur le poste et 1 sur l'organisation de l'équipe.",
        ],
        "target_seconds": 120,
        "difficulty": "moyenne",
    },
]

# Questions techniques par famille de métiers.
TECHNICAL_BANK = {
    "informatique": [
        {
            "question": "Décrivez un projet technique dont vous êtes fier(e). Quels choix avez-vous faits et pourquoi ?",
            "expected_points": [
                "Contexte, contraintes et objectif du projet",
                "Choix techniques justifiés (simplicité, performance, coût)",
                "Qualité : tests, revue de code, sécurité",
                "Résultat mesuré et leçon apprise",
            ],
            "follow_up": "Quel compromis technique regrettez-vous aujourd'hui ?",
            "answer_tips": [
                "Expliquez le pourquoi avant le comment.",
                "Citez une alternative écartée et la raison.",
            ],
        },
        {
            "question": "Racontez un incident ou un bug difficile en production. Comment l'avez-vous diagnostiqué et corrigé ?",
            "expected_points": [
                "Symptômes et impact utilisateur",
                "Méthode d'investigation (logs, reproduction, hypothèses)",
                "Correctif, test de non-régression et communication",
                "Prévention mise en place ensuite",
            ],
            "follow_up": "Comment avez-vous communiqué pendant l'incident ?",
            "answer_tips": [
                "Structurez : détection, diagnostic, correction, prévention.",
                "Montrez que vous avez rassuré les utilisateurs et appris.",
            ],
        },
    ],
    "data": [
        {
            "question": "Comment vérifiez-vous la qualité d'un jeu de données avant de l'analyser ou de l'utiliser ?",
            "expected_points": [
                "Contrôles de complétude, doublons, valeurs aberrantes",
                "Traçabilité et documentation des transformations",
                "Hypothèses explicites et limites de l'analyse",
                "Restitution claire pour un public non technique",
            ],
            "follow_up": "Que faites-vous si une donnée clé manque ?",
            "answer_tips": [
                "Parlez de la qualité avant de parler de modèle.",
                "Donnez un exemple de donnée trompeuse détectée.",
            ],
        }
    ],
    "marketing": [
        {
            "question": "Présentez une campagne ou un contenu que vous avez piloté. Quels indicateurs avez-vous suivis et qu'avez-vous ajusté ?",
            "expected_points": [
                "Objectif et cible clairement définis",
                "Canaux, message et budget choisis",
                "Indicateurs suivis (portée, conversion, coût par lead)",
                "Ajustements réalisés et résultat final",
            ],
            "follow_up": "Quel indicateur vous a le plus surpris ?",
            "answer_tips": [
                "Partez de l'objectif business, pas du canal.",
                "Un chiffre vaut mieux qu'un adjectif.",
            ],
        },
        {
            "question": "Comment construiriez-vous un plan de contenu pour une marque qui veut gagner en visibilité en 3 mois ?",
            "expected_points": [
                "Compréhension de l'audience et du positionnement",
                "Piliers de contenu et formats choisis",
                "Calendrier réaliste et répartition des canaux",
                "Mesure de la performance et ajustements",
            ],
            "follow_up": "Quels 3 indicateurs suivriez-vous en priorité ?",
            "answer_tips": [
                "Proposez 3 piliers maximum pour rester cohérent.",
                "Prévoyez un rythme tenable plutôt qu'un pic de publications.",
            ],
        },
    ],
    "finance": [
        {
            "question": "Racontez une analyse financière ou un contrôle que vous avez réalisé. Comment avez-vous détecté une anomalie ?",
            "expected_points": [
                "Périmètre et enjeux financiers",
                "Méthode de contrôle et sources utilisées",
                "Anomalie identifiée et action corrective",
                "Gain ou risque évité",
            ],
            "follow_up": "Comment sécurisez-vous vos calculs ?",
            "answer_tips": [
                "Montrez votre rigueur : rapprochements, double contrôle, traçabilité.",
                "Expliquez l'impact pour l'entreprise, pas seulement le calcul.",
            ],
        }
    ],
    "sante": [
        {
            "question": "Décrivez une situation où un patient ou sa famille était difficile à rassurer. Comment avez-vous géré l'échange ?",
            "expected_points": [
                "Écoute active et respect de la dignité",
                "Explication claire et adaptée au niveau de compréhension",
                "Respect des protocoles et alerte si nécessaire",
                "Résultat pour le patient et l'équipe",
            ],
            "follow_up": "Comment avez-vous protégé votre propre équilibre émotionnel ?",
            "answer_tips": [
                "Montrez l'articulation entre empathie et protocole.",
                "Parlez du relais avec l'équipe soignante.",
            ],
        }
    ],
    "enseignement": [
        {
            "question": "Comment adaptez-vous votre pédagogie à des élèves de niveaux très différents ?",
            "expected_points": [
                "Diagnostic des besoins et des acquis",
                "Différenciation des supports et des activités",
                "Évaluation formative et remédiation",
                "Climat de classe et implication des élèves",
            ],
            "follow_up": "Comment mesurez-vous les progrès d'un élève en difficulté ?",
            "answer_tips": [
                "Donnez un exemple concret d'activité différenciée.",
                "Montrez comment vous associez les familles ou l'équipe pédagogique.",
            ],
        }
    ],
    "commerce": [
        {
            "question": "Racontez une négociation ou un refus client difficile. Comment avez-vous rebondi ?",
            "expected_points": [
                "Compréhension du besoin et des critères de décision",
                "Argumentation par la valeur, pas par le prix seul",
                "Options proposées et prochaine étape obtenue",
                "Résultat ou apprentissage mesurable",
            ],
            "follow_up": "Quelle objection revenait le plus souvent ?",
            "answer_tips": [
                "Posez des questions avant de défendre votre offre.",
                "Distinguez la position du client de son intérêt réel.",
            ],
        }
    ],
    "rh": [
        {
            "question": "Comment structurez-vous un recrutement pour éviter les biais et choisir le bon profil ?",
            "expected_points": [
                "Critères de succès définis avant les entretiens",
                "Questions identiques et grille d'évaluation",
                "Évaluation des comportements passés (STAR)",
                "Expérience candidat et diversité",
            ],
            "follow_up": "Comment gérez-vous un désaccord entre deux évaluateurs ?",
            "answer_tips": [
                "Parlez de preuves, pas d'impressions.",
                "Montrez comment vous avez amélioré la qualité d'un recrutement.",
            ],
        }
    ],
    "design": [
        {
            "question": "Présentez un projet de design de votre portfolio. Comment avez-vous pris en compte les retours et les contraintes ?",
            "expected_points": [
                "Problème utilisateur et objectif du projet",
                "Processus de recherche, maquettage et itérations",
                "Gestion des retours et arbitrages",
                "Résultat mesuré ou validation utilisateur",
            ],
            "follow_up": "Comment défendez-vous un choix de design contesté ?",
            "answer_tips": [
                "Racontez le processus, pas seulement la jolie image finale.",
                "Montrez ce que vous avez appris des retours.",
            ],
        }
    ],
    "ingenierie": [
        {
            "question": "Décrivez un projet technique soumis à de fortes contraintes de sécurité, de coût ou de délai.",
            "expected_points": [
                "Contraintes et risques identifiés",
                "Choix techniques et arbitrages",
                "Respect des normes et de la sécurité",
                "Résultat et prévention des risques",
            ],
            "follow_up": "Quel risque vous a le plus surpris ?",
            "answer_tips": [
                "Montrez que la sécurité est un critère de conception, pas une formalité.",
                "Chiffrez l'impact des arbitrages.",
            ],
        }
    ],
    "logistique": [
        {
            "question": "Racontez un retard ou une rupture de stock que vous avez géré. Quelles actions avez-vous menées ?",
            "expected_points": [
                "Détection rapide et analyse des causes",
                "Coordination fournisseurs, transport et clients",
                "Plan de secours et arbitrages",
                "Résultat et amélioration du processus",
            ],
            "follow_up": "Comment prévenez-vous ce type d'incident aujourd'hui ?",
            "answer_tips": [
                "Montrez la chaîne de décision et la communication.",
                "Parlez des indicateurs de stock ou de délai.",
            ],
        }
    ],
    "hotellerie": [
        {
            "question": "Un client mécontent se plaint devant d'autres clients. Comment gérez-vous la situation ?",
            "expected_points": [
                "Écoute et reconnaissance du problème",
                "Solution immédiate et discrète",
                "Respect des procédures et de l'équipe",
                "Suivi du client et amélioration du service",
            ],
            "follow_up": "Quelle est la limite de ce que vous pouvez offrir au client ?",
            "answer_tips": [
                "Séparez l'émotion du problème à résoudre.",
                "Montrez votre connaissance des procédures de l'établissement.",
            ],
        }
    ],
    "droit": [
        {
            "question": "Comment garantissez-vous la conformité d'un dossier dans un délai serré ?",
            "expected_points": [
                "Identification des obligations et des sources",
                "Méthode de vérification et de traçabilité",
                "Gestion des risques et escalade",
                "Résultat et prévention",
            ],
            "follow_up": "Que faites-vous si une pièce essentielle manque ?",
            "answer_tips": [
                "Montrez votre méthode de contrôle et vos priorités.",
                "Distinguez le risque juridique du risque opérationnel.",
            ],
        }
    ],
    "agriculture": [
        {
            "question": "Comment adaptez-vous votre travail aux aléas climatiques ou sanitaires ?",
            "expected_points": [
                "Observation et diagnostic de la situation",
                "Plan d'action adapté (irrigation, traitement, calendrier)",
                "Suivi des indicateurs de rendement ou de qualité",
                "Résultat et prévention",
            ],
            "follow_up": "Quelle décision avez-vous prise face à un aléa imprévu ?",
            "answer_tips": [
                "Appuyez-vous sur un exemple concret de parcelle ou d'élevage.",
                "Parlez des mesures de prévention et de durabilité.",
            ],
        }
    ],
    "administratif": [
        {
            "question": "Comment gérez-vous plusieurs demandes urgentes venant de personnes différentes ?",
            "expected_points": [
                "Priorisation selon l'impact et les délais",
                "Communication claire aux demandeurs",
                "Traçabilité et suivi des dossiers",
                "Résultat et amélioration de l'organisation",
            ],
            "follow_up": "Comment relancez-vous un dossier bloqué ?",
            "answer_tips": [
                "Montrez une méthode simple et reproductible.",
                "Insistez sur la fiabilité et la confidentialité.",
            ],
        }
    ],
    "generique": [
        {
            "question": "Donnez un exemple concret de problème que vous avez résolu dans votre domaine. Quelle a été votre démarche ?",
            "expected_points": [
                "Problème et enjeu clairement décrits",
                "Analyse des causes et options envisagées",
                "Action personnelle et collaboration",
                "Résultat mesurable et apprentissage",
            ],
            "follow_up": "Qu'auriez-vous fait différemment ?",
            "answer_tips": [
                "Choisissez un exemple proche des missions du poste.",
                "Détaillez votre contribution personnelle plutôt que le collectif.",
            ],
        }
    ],
}


def _technical_questions(family_id: str) -> list[dict]:
    entries = TECHNICAL_BANK.get(family_id) or TECHNICAL_BANK["generique"]
    questions = []
    for entry in entries:
        questions.append(
            {
                "category": "Compétences techniques",
                "competency": "Expertise métier",
                "star_focus": "Action + Résultat",
                "target_seconds": 180,
                "difficulty": "moyenne",
                **entry,
            }
        )
    return questions


def generate_interview_questions(role_title: str, opportunity=None, level: str = "junior") -> dict:
    """PrimeInterview : génère un jeu de questions structurées selon le métier et le niveau.

    Le premier bloc est toujours comportemental (présentation), ce qui permet au
    candidat de s'échauffer avant les questions techniques.
    """
    skills = []
    company = ""
    if opportunity is not None:
        role_title = opportunity.title
        skills = [s.name for s in opportunity.required_skills.all()]
        level = opportunity.experience_level or level
        company = getattr(getattr(opportunity, "company", None), "name", "") or ""

    family = detect_job_family(role_title, " ".join(skills), getattr(opportunity, "domain", "") if opportunity else "")
    family_id = family_id_for(family)

    common = QUESTION_BANK_COMMON[:2] + QUESTION_BANK_COMMON[2:7] + QUESTION_BANK_COMMON[7:]
    questions: list[dict] = []
    for entry in common:
        questions.append(
            {
                "id": len(questions) + 1,
                **entry,
            }
        )

    # Insère une question technique métier juste avant les prétentions.
    technical = _technical_questions(family_id)
    insert_at = max(2, len(questions) - 1)
    for offset, entry in enumerate(technical):
        questions.insert(
            insert_at + offset,
            {
                "id": 0,
                **entry,
            },
        )

    for index, question in enumerate(questions, start=1):
        question["id"] = index

    level_label = {
        "sans_experience": "débutant",
        "junior": "junior",
        "intermediaire": "intermédiaire",
        "senior": "senior",
    }.get(str(level), str(level) or "junior")

    payload = {
        "target_role": role_title,
        "company": company,
        "level": level_label,
        "job_family": {"id": family_id, "label": family["label"]},
        "skills_focus": skills,
        "method": "Entretien structuré + STAR",
        "duration_minutes": 30,
        "questions": questions,
        "preparation_tips": [
            "Préparez 3 histoires STAR : une réussite, un échec, un conflit.",
            "Pour chaque histoire, notez un chiffre qui prouve le résultat.",
            "Relisez l'offre et reliez chaque compétence exigée à un exemple.",
            "Préparez 2 questions à poser au recruteur sur les missions et l'équipe.",
        ],
    }

    # Gemini enrichit les questions deterministes sans jamais remplacer le
    # contrat de réponse (method, job_family, grille STAR, etc.).
    llm_res = try_llm_json(
        "Tu es PrimeInterview, coach d'entretien senior francophone. Pour chaque question du poste, "
        "propose une variante adaptée au contexte réel (question), des conseils de réponse STAR concrets "
        "(answer_tips), une question de relance du recruteur (follow_up) et l'angle STAR clé (star_focus). "
        "Retourne UNIQUEMENT un JSON {questions: [{question, answer_tips, follow_up, star_focus}]}.",
        f"Poste: {role_title}, Entreprise: {company or 'non précisée'}, Niveau: {level}, "
        f"Famille: {family['label']}, Compétences clés: {', '.join(skills) or family.get('competencies', [])[:6]}. "
        f"Nombre de questions à traiter: {min(len(questions), 10)}. Traite uniquement ces "
        f"{min(len(questions), 10)} premières questions dans l'ordre : "
        + " | ".join(q["question"][:90] for q in questions[:10]),
        max_tokens=6144,
    )
    if llm_res and isinstance(llm_res.get("questions"), list):
        for index, entry in enumerate(llm_res["questions"][: len(questions)]):
            if not isinstance(entry, dict):
                continue
            for source_key, target_key in (
                ("answer_tips", "gemini_tip"),
                ("follow_up", "gemini_follow_up"),
                ("star_focus", "gemini_star_focus"),
            ):
                value = entry.get(source_key)
                if isinstance(value, list):
                    value = " ; ".join(str(v).strip() for v in value if str(v).strip())
                if isinstance(value, str) and value.strip():
                    questions[index][target_key] = value.strip()
            if isinstance(entry, dict) and isinstance(entry.get("question"), str) and entry["question"].strip():
                # Variante personnalisée proposée par Gemini à partir de l'entreprise/poste
                questions[index]["gemini_question"] = entry["question"].strip()

    payload["ai_source"] = get_last_llm_meta()["ai_source"] if llm_res else "local"
    payload["ai_model"] = get_last_llm_meta().get("ai_model") if llm_res else None
    return payload


def evaluate_interview_answer(question: str, answer: str, expected_points: list | None = None) -> dict:
    """Évalue une réponse d'entretien avec une grille STAR explicite (0–100)."""
    expected_points = expected_points or []
    clean_answer = (answer or "").strip()
    normalized = _normalize(clean_answer)
    words = re.findall(r"\w+", clean_answer)
    word_count = len(words)
    sentences = [s for s in re.split(r"[.!?]+", clean_answer) if s.strip()]

    # 1. Clarté : longueur utile, phrases construites, absence de remplissage.
    fillers = sum(normalized.count(filler) for filler in ("euh", "genre", "en fait", "du coup", "voila"))
    if 45 <= word_count <= 230:
        clarity_score = 90
    elif 25 <= word_count < 45:
        clarity_score = 72
    elif 230 < word_count <= 320:
        clarity_score = 70
    elif word_count >= 15:
        clarity_score = 58
    else:
        clarity_score = 30
    if sentences and word_count / max(1, len(sentences)) > 45:
        clarity_score -= 8
    clarity_score = max(0, min(100, clarity_score - fillers * 4))

    # 2. Structure STAR : chaque composante est détectée par des indices.
    star_breakdown = {}
    star_labels = {
        "situation": "Situation",
        "tache": "Tâche",
        "action": "Action",
        "resultat": "Résultat",
    }
    for key, cues in STAR_CUES.items():
        hits = sum(1 for cue in cues if cue in normalized)
        detail = 100 if hits >= 2 else 70 if hits == 1 else 20
        # Une composante explicitement nommée est un signal fort.
        if key in normalized:
            detail = max(detail, 85)
        star_breakdown[key] = {
            "label": star_labels[key],
            "score": detail,
            "detected": hits > 0,
        }
    star_score = round(
        star_breakdown["situation"]["score"] * 0.2
        + star_breakdown["tache"]["score"] * 0.1
        + star_breakdown["action"]["score"] * 0.6
        + star_breakdown["resultat"]["score"] * 0.1
    )

    # 3. Impact concret : chiffres, verbes de résultat, comparaison avant/après.
    has_metrics = bool(re.search(r"\d+", clean_answer))
    has_result_words = _has_any(normalized, STAR_CUES["resultat"])
    has_comparison = _has_any(normalized, ("avant", "apres", "par rapport", "contre", "economie"))
    impact_score = 35
    if has_metrics:
        impact_score += 35
    if has_result_words:
        impact_score += 20
    if has_comparison:
        impact_score += 10
    impact_score = min(100, impact_score)

    # 4. Pertinence : recouvrement avec les points attendus et la question.
    point_tokens = {
        token
        for point in expected_points
        for token in re.findall(r"[a-z0-9]{4,}", _normalize(point))
    }
    answer_tokens = set(re.findall(r"[a-z0-9]{4,}", normalized))
    if point_tokens:
        overlap = len(point_tokens & answer_tokens) / max(1, len(point_tokens))
        relevance_score = round(40 + min(60, overlap * 100))
    else:
        question_tokens = set(re.findall(r"[a-z0-9]{4,}", _normalize(question)))
        overlap = len(question_tokens & answer_tokens) / max(1, len(question_tokens))
        relevance_score = round(45 + min(55, overlap * 100))
    if word_count < 25:
        relevance_score = min(relevance_score, 55)

    # 5. Appropriation : « j'ai » plutôt que « on » ou « nous ».
    first_person = len(re.findall(r"\bj'?ai\b|\bje\b", normalized))
    collective = len(re.findall(r"\bnous\b|\bon\b", normalized))
    ownership_score = 85 if first_person > collective else 65 if first_person else 45
    if first_person >= 3:
        ownership_score = min(100, ownership_score + 10)

    overall = round(
        clarity_score * 0.20
        + star_score * 0.35
        + impact_score * 0.20
        + relevance_score * 0.20
        + ownership_score * 0.05
    )

    if overall >= 85:
        score_label = "Excellent — réponse structurée et convaincante"
    elif overall >= 70:
        score_label = "Solide — quelques précisions à ajouter"
    elif overall >= 55:
        score_label = "Correct — structure à renforcer"
    else:
        score_label = "À retravailler — préparez un exemple STAR complet"

    feedback = []
    strengths = []
    improvements = []

    if word_count < 25:
        feedback.append("Développez davantage votre réponse (visez 60 à 150 mots structurés).")
        improvements.append("Allongez la réponse avec un exemple concret et un résultat.")
    elif word_count > 260:
        feedback.append("Réponse trop longue : gardez l'essentiel et supprimez les détours.")
        improvements.append("Visez 90 à 150 secondes à l'oral, soit environ 150 mots.")
    else:
        feedback.append("Longueur adaptée pour une réponse orale claire et synthétique.")
        strengths.append("Longueur adaptée à un échange d'entretien.")

    if star_breakdown["action"]["detected"] and star_breakdown["resultat"]["detected"]:
        feedback.append("Bonne présence de l'action personnelle et du résultat : c'est le cœur d'une réponse STAR.")
        strengths.append("Action personnelle et résultat identifiables.")
    else:
        feedback.append("Complétez la structure STAR : Situation, Tâche, Action, Résultat.")
        improvements.append("Précisez ce que vous avez fait personnellement, puis le résultat obtenu.")

    if not has_metrics:
        feedback.append("Ajoutez un résultat chiffré ou concret pour renforcer votre crédibilité.")
        improvements.append("Ajoutez un chiffre : pourcentage, délai, budget, nombre de personnes ou de clients.")
    else:
        feedback.append("Bon réflexe d'appuyer votre propos par des éléments factuels/chiffrés.")
        strengths.append("La réponse contient des éléments chiffrés.")

    if ownership_score < 70:
        feedback.append("Utilisez davantage « j'ai » pour montrer votre contribution personnelle.")
        improvements.append("Distinguez votre rôle de celui du groupe.")
    else:
        strengths.append("Votre contribution personnelle est claire.")

    if relevance_score >= 70 and expected_points:
        strengths.append("La réponse couvre une bonne partie des points attendus.")

    if expected_points:
        feedback.append("Points à couvrir : " + " ; ".join(expected_points[:4]) + ".")

    missing_star = [
        star_labels[key]
        for key, data in star_breakdown.items()
        if not data["detected"]
    ]

    model_outline = [
        "Situation : le contexte en une phrase (où, quand, avec qui).",
        "Tâche : votre responsabilité précise et l'objectif mesurable.",
        "Action : 2 à 3 actions que vous avez menées personnellement.",
        "Résultat : un chiffre ou un fait vérifiable, puis ce que vous en avez appris.",
    ]
    if missing_star:
        model_outline.append("À compléter en priorité : " + ", ".join(missing_star) + ".")

    if not improvements:
        improvements.append(
            "Terminez par la leçon apprise : ce que vous feriez différemment aujourd'hui."
        )

    result = {
        "overall_score": overall,
        "score_label": score_label,
        "criteria": {
            "clarte": clarity_score,
            "structure_star": star_score,
            "impact_concret": impact_score,
            "pertinence": relevance_score,
            "appropriation": ownership_score,
        },
        "star_breakdown": star_breakdown,
        "word_count": word_count,
        "strengths": strengths,
        "improvements": improvements[:5],
        "feedback": feedback,
        "model_outline": model_outline,
        "expected_points": expected_points,
        "next_steps": [
            "Réécrivez la réponse en 4 phrases : Situation, Tâche, Action, Résultat.",
            "Ajoutez un chiffre vérifiable et une leçon apprise.",
            "Entraînez-vous à voix haute en 90 secondes, puis réévaluez.",
        ],
    }

    # Analyse sémantique par Gemini : feedback personnalisé sur le contenu réel de
    # la réponse, exemple STAR amélioré (sans faits inventés) et question de relance.
    result["ai_source"] = "local"
    if len(words) >= 4:
        points_txt = ", ".join(str(p) for p in expected_points[:8]) if expected_points else "non précisés"
        llm_eval = try_llm_json(
            (
                "Tu es un recruteur senior et coach d'entretien francophone sur Prime Job. "
                "Tu évalues la réponse RÉELLE du candidat (pas une réponse générique). "
                "Règles : ne sois pas complaisant si la réponse est vague ou hors sujet ; cite des éléments précis de sa réponse ; "
                "n'invente AUCUN chiffre, diplôme ou expérience dans la réponse modèle — structure et valorise uniquement ce que le candidat a donné "
                "(si un chiffre manque, écris [à chiffrer] à l'endroit utile). "
                "Retourne uniquement un JSON avec : personalized_feedback (string, 3 phrases d'analyse directe et utile), "
                "strengths (liste de 2 à 3 points forts réellement présents dans sa réponse, ou liste vide si aucun), "
                "improvements (liste de 2 à 4 conseils concrets et spécifiques à corriger), "
                "model_answer (string : une version STAR améliorée, fluide et crédible, de SA réponse en 120 mots max), "
                "follow_up_question (string : une question de relance difficile mais réaliste qu'un recruteur poserait sur SA réponse)."
            ),
            f"Question d'entretien : {question}\nPoints attendus : {points_txt}\n"
            f"Réponse du candidat (score grille STAR indicatif {overall}/100) : {clean_answer[:3000]}",
            max_tokens=1800,
        )
        meta = get_last_llm_meta()
        if isinstance(llm_eval, dict) and meta["ai_source"] in ("gemini", "openai"):
            def _clean_list(val, n):
                if not isinstance(val, list):
                    return []
                out = []
                for x in val:
                    txt = str(x or "").strip()
                    if txt and txt not in out:
                        out.append(txt)
                return out[:n]

            ai_strengths = _clean_list(llm_eval.get("strengths"), 3)
            ai_improvements = _clean_list(llm_eval.get("improvements"), 4)
            result["ai_review"] = {
                "personalized_feedback": str(llm_eval.get("personalized_feedback") or "").strip(),
                "strengths": ai_strengths,
                "improvements": ai_improvements,
                "model_answer": str(llm_eval.get("model_answer") or "").strip(),
                "follow_up_question": str(llm_eval.get("follow_up_question") or "").strip(),
            }
            # Mettre en avant les conseils IA les plus pertinents dans la liste principale
            merged = ai_improvements + [i for i in result["improvements"] if i not in ai_improvements]
            result["improvements"] = merged[:6]
            result["ai_source"] = meta["ai_source"]
            result["ai_model"] = meta.get("ai_model")
    return result
