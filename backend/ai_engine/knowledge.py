"""Socle de connaissances de PrimeAssistant.

Synthèse originale de principes classiques de développement personnel,
marketing et management : objectifs, habitudes, priorisation, communication,
négociation, personal branding, 4P, proposition de valeur, vente, tarification,
fidélisation, management d'équipe, délégation, feedback, recrutement, gestion
de projet, décision, conflit et conduite du changement.

Aucun extrait d'ouvrage n'est reproduit : seuls des concepts et frameworks
publics sont reformulés pour être actionnables sur Prime Job.
"""

import re
import unicodedata


def _normalize(text: str) -> str:
    text = unicodedata.normalize("NFKD", text or "")
    text = "".join(char for char in text if not unicodedata.combining(char))
    return re.sub(r"\s+", " ", text.lower()).strip()


def _has(question: str, keyword: str) -> bool:
    return bool(re.search(rf"\b{re.escape(keyword)}", question))


KNOWLEDGE_TOPICS: list[dict] = [
    {
        "id": "developpement_personnel",
        "keywords": (
            "developpement personnel", "se developper", "croissance personnelle",
            "connaissance de soi", "mieux etre", "epanouissement", "amelioration personnelle",
            "travail sur soi", "prendre soin de moi", "qualite de vie",
        ),
        "answer": (
            "Le développement personnel, c'est progresser sur quatre axes : se connaître (valeurs, forces, "
            "limites), agir (habitudes, objectifs, discipline), apprendre (compétences, lecture, retour "
            "d'expérience) et relationner (communication, limites, confiance). On avance par petits pas "
            "mesurables, pas par une transformation spectaculaire. Choisissez un seul axe, une action de "
            "10 minutes par jour, et mesurez chaque semaine."
        ),
        "tips": [
            "Commencez par un bilan honnête : 3 forces, 2 limites, 1 compétence à renforcer ce mois-ci.",
            "Reliez chaque objectif personnel à un bénéfice concret pour votre travail ou vos relations.",
            "Tenez un journal de 5 lignes le soir : ce qui a marché, ce qui a bloqué, la prochaine action.",
            "Alternez effort et récupération : le repos fait partie de la progression.",
        ],
        "role_tips": {
            "CANDIDAT": "Reliez votre développement personnel à votre projet professionnel : confiance, prise de parole et compétences se voient en entretien.",
            "RECRUTEUR": "Un manager qui progresse sur l'écoute et le feedback améliore directement la performance de son équipe.",
            "PRESTATAIRE": "Travaillez votre discipline commerciale : prospection régulière, suivi des demandes et amélioration continue.",
        },
        "sources": ["Les 7 habitudes (S. Covey)", "Mindset (C. Dweck)", "Atomic Habits (J. Clear)"],
    },
    {
        "id": "objectifs",
        "keywords": (
            "objectif", "objectifs", "but", "smart", "okr", "plan d action",
            "planifier", "planification", "vision", "vision de vie", "ikigai",
            "sens de la vie", "mission de vie", "woop",
        ),
        "answer": (
            "Un bon objectif est spécifique, mesurable, atteignable, pertinent et daté (méthode SMART). "
            "Décomposez-le en 2 à 4 résultats clés concrets, puis en une première action que vous pouvez "
            "faire aujourd'hui : c'est elle qui transforme l'intention en progrès."
        ),
        "tips": [
            "Écrivez l'objectif au présent et avec un chiffre : « publier 3 offres par semaine » plutôt que « recruter plus ».",
            "Distinguez le résultat (ce que vous voulez obtenir) de l'action (ce que vous contrôlez).",
            "Faites un point de 10 minutes chaque vendredi : ce qui a avancé, ce qui bloque, la prochaine étape.",
        ],
        "role_tips": {
            "CANDIDAT": "Votre objectif peut être : « décrocher 2 entretiens en 30 jours » — mesurez le nombre de candidatures ciblées, pas le nombre d'envois en masse.",
            "RECRUTEUR": "Un OKR utile : « réduire le délai de recrutement de 30 % » avec des résultats clés mesurables chaque semaine.",
            "PRESTATAIRE": "Fixez un objectif commercial simple : nombre de demandes qualifiées ou chiffre d'affaires mensuel, pas seulement des abonnés.",
        },
        "sources": ["Objectifs SMART", "OKR", "WOOP (S. Oettingen)"],
    },
    {
        "id": "habitudes",
        "keywords": (
            "habitude", "habitudes", "routine", "discipline", "regulier", "chaque jour",
            "tenir sur la duree", "procastination", "procrastination",
        ),
        "answer": (
            "Une habitude s'installe par une boucle : déclencheur → envie → action → récompense. "
            "Rendez le déclencheur évident, l'action facile (règle des 2 minutes) et la récompense immédiate. "
            "L'environnement compte plus que la volonté : préparez ce qui rend le bon comportement simple."
        ),
        "tips": [
            "Accrochez la nouvelle habitude à une routine existante : « après mon café, j'envoie 2 candidatures ciblées ».",
            "Commencez ridiculement petit : 5 minutes valent mieux qu'une séance parfaite jamais faite.",
            "Suivez la régularité, pas la perfection : ne ratez jamais deux fois de suite.",
        ],
        "role_tips": {
            "CANDIDAT": "Bloquez 30 minutes fixes par jour pour la recherche d'emploi : c'est plus efficace que 4 heures un dimanche.",
            "RECRUTEUR": "Instaurez un rituel de tri des candidatures chaque matin à heure fixe.",
        },
        "sources": ["Atomic Habits (J. Clear)", "Le pouvoir des habitudes (C. Duhigg)"],
    },
    {
        "id": "priorisation",
        "keywords": (
            "prioriser", "priorite", "priorites", "gestion du temps", "gerer mon temps",
            "mon temps", "temps", "organisation",
            "eisenhower", "pareto", "80 20", "planning", "agenda", "too much",
        ),
        "answer": (
            "Priorisez avec la matrice d'Eisenhower : urgent/important. Traitez d'abord l'important non urgent "
            "(préparation, prospection, apprentissage), déléguez ou supprimez le reste. Appliquez aussi le "
            "principe de Pareto : souvent, 20 % des actions produisent 80 % du résultat."
        ),
        "tips": [
            "Choisissez chaque matin 1 à 3 tâches prioritaires (MIT) et faites la plus difficile en premier.",
            "Bloquez des créneaux au calendrier : une tâche sans créneau n'existe pas.",
            "Regroupez les petites tâches (messages, relances) en un seul lot pour protéger votre concentration.",
        ],
        "sources": ["La matrice d'Eisenhower", "Le principe de Pareto", "Deep Work (C. Newport)"],
    },
    {
        "id": "focus",
        "keywords": (
            "concentr", "se concentrer", "focus", "distraction", "deep work", "efficacite",
            "productivite", "multitache", "notifications",
        ),
        "answer": (
            "Le cerveau change de contexte lentement : le multitâche coûte du temps et de la qualité. "
            "Travaillez par blocs de 25 à 90 minutes sur une seule tâche, notifications coupées, puis "
            "accordez-vous une vraie pause. La qualité de l'attention produit plus que la quantité d'heures."
        ),
        "tips": [
            "Coupez les notifications et fermez les onglets inutiles pendant un bloc de travail.",
            "Terminez chaque bloc en notant la prochaine action : la reprise sera immédiate.",
            "Protégez une plage « deep work » par jour, même 45 minutes.",
        ],
        "sources": ["Deep Work (C. Newport)", "Pomodoro"],
    },
    {
        "id": "motivation",
        "keywords": (
            "motiv", "confiance en moi", "confiance", "decourage",
            "doute", "peur", "imposteur", "abandonner", "perseverance",
        ),
        "answer": (
            "La motivation suit l'action plus qu'elle ne la précède : commencez petit, accumulez des preuves "
            "de progrès et célébrez-les. Adoptez un état d'esprit de croissance : une compétence s'entraîne, "
            "elle n'est pas une fatalité. En cas de doute, revenez à vos réalisations concrètes et à une "
            "prochaine étape très simple."
        ),
        "tips": [
            "Tenez une liste de « petites victoires » : 3 preuves de progrès par semaine.",
            "Remplacez « je dois réussir » par « je vais apprendre en essayant ».",
            "Parlez-vous comme à un ami : exigence oui, humiliation non.",
        ],
        "role_tips": {
            "CANDIDAT": "Un refus ne mesure pas votre valeur : notez ce qui a été appris et ajustez la prochaine candidature.",
            "RECRUTEUR": "Reconnaissez publiquement les progrès de votre équipe : la reconnaissance nourrit la motivation durablement.",
        },
        "sources": ["Mindset (C. Dweck)", "Les 7 habitudes (S. Covey)"],
    },
    {
        "id": "estime",
        "keywords": (
            "estime de soi", "estime", "confiance en soi", "valeur de soi",
            "auto critique", "autocritique", "croire en moi", "affirmation de soi",
            "assertivite", "dire non", "poser mes limites", "limites",
        ),
        "answer": (
            "L'estime de soi se construit par des preuves, pas par des affirmations. Agissez sur trois "
            "leviers : les petits engagements tenus (vous prouver que vous êtes fiable), le dialogue "
            "intérieur (parlez-vous comme à un ami) et les limites (dire non sans vous justifier 10 minutes). "
            "L'assertivité, c'est exprimer un besoin avec respect : « je constate…, j'ai besoin de…, je "
            "propose… »."
        ),
        "tips": [
            "Notez chaque soir une action dont vous êtes fier : la confiance se nourrit de faits.",
            "Pour dire non : « Je ne peux pas m'engager cette semaine, je peux t'aider à partir de lundi. »",
            "Remplacez « je suis nul » par « je ne sais pas encore, voici comment j'apprends ».",
            "Arrêtez de vous comparer aux profils en ligne : comparez-vous à vous-même il y a 3 mois.",
        ],
        "role_tips": {
            "CANDIDAT": "Une candidature refusée ne dit rien de votre valeur : elle dit quelque chose d'un besoin précis à un moment précis.",
            "RECRUTEUR": "Reconnaître un travail bien fait coûte 30 secondes et construit la confiance de toute une équipe.",
        },
        "sources": ["L'estime de soi (C. André)", "Assertivité"],
    },
    {
        "id": "zone_confort",
        "keywords": (
            "zone de confort", "sortir de ma zone", "sortir de sa zone", "echec", "echouer",
            "erreur", "surmonter un echec", "courage", "risque", "peur de rater",
        ),
        "answer": (
            "La zone de confort s'élargit par petites expositions répétées : prenez une action légèrement "
            "inconfortable, observez ce qui se passe et recommencez. L'échec n'est pas un verdict, c'est une "
            "donnée : notez ce qui a été appris et ajustez. Le courage n'est pas l'absence de peur, c'est "
            "avancer avec elle."
        ),
        "tips": [
            "Choisissez une « peur à faible risque » par semaine : poser une question, publier un post, demander un retour.",
            "Après un échec, écrivez 3 apprentissages et 1 action corrigée : c'est le seul usage utile de l'erreur.",
            "Fixez un objectif d'essais plutôt qu'un objectif de réussite : 10 tentatives valent mieux qu'1 perfection.",
        ],
        "role_tips": {
            "CANDIDAT": "Postulez à une offre légèrement au-dessus de votre niveau : c'est en essayant que le niveau monte.",
            "PRESTATAIRE": "Proposez un nouveau service à 3 clients existants avant de le mettre en avant publiquement.",
        },
        "sources": ["Mindset (C. Dweck)", "Antifragile (N. Taleb)"],
    },
    {
        "id": "gratitude",
        "keywords": (
            "rester positif", "pensee positive", "optimisme", "gratitude", "journal",
            "recadrage", "voir le bon cote", "mental",
        ),
        "answer": (
            "La positivité utile n'est pas ignorer le problème : c'est le recadrer sans le nier. Trois "
            "pratiques simples : noter 3 choses qui vont bien (gratitude), chercher ce que vous contrôlez "
            "dans une situation difficile, et transformer une plainte en demande concrète. Évitez la "
            "positivité toxique : accueillir une émotion négative est déjà une compétence."
        ),
        "tips": [
            "Chaque soir, notez 3 réussites ou mercis de la journée, même minuscules.",
            "Face à un problème, écrivez deux colonnes : « ce que je subis » / « ce que je peux faire ».",
            "Remplacez « c'est nul » par « qu'est-ce qui manque, et quelle est la première étape ? ».",
        ],
        "sources": ["Les 7 habitudes (S. Covey)", "Psychologie positive"],
    },
    {
        "id": "stress",
        "keywords": (
            "stress", "anxiete", "angoisse", "burn out", "burnout", "epuise",
            "epuisement", "equilibre vie pro", "sommeil", "relaxation",
        ),
        "answer": (
            "Le stress chronique diminue la mémoire, la concentration et la qualité des décisions. "
            "Agissez sur trois leviers : le corps (sommeil, mouvement, respiration lente), les limites "
            "(horaires, pauses, déconnexion) et le soutien (parler à quelqu'un, demander de l'aide). "
            "Si l'épuisement dure, consultez un professionnel de santé."
        ),
        "tips": [
            "Respiration 4-6 : inspirez 4 secondes, expirez 6 secondes, pendant 2 minutes.",
            "Définissez une heure de fin de journée et coupez les notifications professionnelles.",
            "Planifiez de vraies pauses : 5 minutes toutes les 60 à 90 minutes.",
        ],
        "sources": ["Gestion du stress", "Hygiène de vie"],
    },
    {
        "id": "emotions",
        "keywords": (
            "emotion", "emotions", "intelligence emotionnelle", "gerer mes emotions",
            "frustration", "tristesse", "reactivite", "impulsivite", "garder mon calme",
            "sang froid", "colere",
        ),
        "answer": (
            "Une émotion est une information, pas un ordre. Nommez-la (« je suis frustré »), repérez ce "
            "qu'elle signale (besoin non satisfait, limite franchie), marquez une pause de 6 secondes, puis "
            "choisissez une réponse. L'intelligence émotionnelle, c'est percevoir, comprendre, réguler et "
            "utiliser l'émotion au service de l'action — pas la supprimer."
        ),
        "tips": [
            "Respiration 4-6 avant de répondre : inspirez 4 secondes, expirez 6 secondes.",
            "Séparez le fait (« il n'a pas répondu ») de l'interprétation (« il me méprise »).",
            "Exprimez un besoin plutôt qu'un reproche : « j'ai besoin d'un délai clair » plutôt que « tu es désorganisé ».",
            "Notez vos déclencheurs pendant une semaine : les schémas deviennent prévisibles, donc gérables.",
        ],
        "role_tips": {
            "RECRUTEUR": "En entretien, accueillez l'émotion du candidat puis ramenez calmement sur les faits : vous obtiendrez des réponses plus justes.",
            "CANDIDAT": "En cas de stress avant un entretien, respirez lentement 2 minutes et relisez 3 réalisations concrètes.",
        },
        "sources": ["Intelligence émotionnelle (D. Goleman)", "Communication non violente (M. Rosenberg)"],
    },
    {
        "id": "recuperation",
        "keywords": (
            "mediter", "meditation", "pleine conscience", "respiration", "dormir",
            "sommeil", "repos", "relaxation", "fatigue", "sport", "marche",
        ),
        "answer": (
            "La récupération fait partie de la performance : sans elle, la concentration, l'humeur et la "
            "mémoire baissent. Pour débuter la méditation, asseyez-vous 5 minutes, concentrez-vous sur la "
            "respiration et ramenez doucement l'attention quand elle part — c'est tout. Pour le sommeil, "
            "gardez des horaires réguliers, coupez les écrans 30 à 60 minutes avant et exposez-vous à la "
            "lumière le matin."
        ),
        "tips": [
            "Méditation express : 3 minutes, dos droit, respiration lente, sans chercher à « vider » votre tête.",
            "Marche de 15 minutes après le déjeuner : effet immédiat sur l'énergie et la clarté mentale.",
            "Pas d'écran ni de caféine dans l'heure qui précède le coucher.",
            "La fatigue chronique n'est pas un manque de volonté : si elle dure, consultez un professionnel de santé.",
        ],
        "sources": ["Pleine conscience (J. Kabat-Zinn)", "Hygiène du sommeil"],
    },
    {
        "id": "apprentissage",
        "keywords": (
            "apprendre", "apprentissage", "formation", "progresser", "competence",
            "entrainement", "pratique deliberee", "reviser", "etudier",
        ),
        "answer": (
            "On apprend mieux par la pratique active que par la relecture : testez-vous, expliquez à voix "
            "haute, refaites sans regarder. Espacez les révisions et travaillez juste au-dessus de votre "
            "niveau actuel, avec un retour rapide sur vos erreurs."
        ),
        "tips": [
            "Méthode Feynman : expliquez le concept comme à un débutant ; là où vous bloquez, révisez.",
            "Répétition espacée : revoyez à J+1, J+3, J+7 plutôt que tout la veille.",
            "Consacrez 70 % du temps à pratiquer et 30 % à lire ou regarder.",
        ],
        "sources": ["Pratique délibérée (K. Ericsson)", "Make It Stick"],
    },
    {
        "id": "livres",
        "keywords": (
            "livre", "livres", "lire", "lecture", "quels livres", "bibliographie",
            "developpement personnel livre",
        ),
        "answer": (
            "Quelques lectures solides pour progresser, à choisir selon votre besoin : « Atomic Habits » "
            "(J. Clear) pour les habitudes, « Deep Work » (C. Newport) pour la concentration, « Mindset » "
            "(C. Dweck) pour l'état d'esprit, « Les 7 habitudes » (S. Covey) pour la vision et les "
            "priorités, « Comment se faire des amis » (D. Carnegie) pour les relations, « Getting to Yes » "
            "(Fisher & Ury) pour la négociation, et « The Lean Startup » (E. Ries) pour entreprendre. Lisez "
            "un livre à la fois et appliquez une seule idée avant de passer au suivant."
        ),
        "tips": [
            "Choisissez le livre qui répond à un problème actuel, pas celui qui fait le plus « sérieux ».",
            "Prenez 5 notes maximum par chapitre et transformez-en une en action cette semaine.",
            "Alternez un livre de fond et un livre pratique pour ne pas accumuler sans appliquer.",
        ],
        "role_tips": {
            "CANDIDAT": "« So Good They Can't Ignore You » (C. Newport) aide à choisir une compétence rare plutôt qu'à courir après une passion vague.",
            "PRESTATAIRE": "« The Lean Startup » et « Built to Last » donnent des repères pour tester une offre sans tout risquer.",
        },
        "sources": ["Atomic Habits", "Deep Work", "Mindset", "Les 7 habitudes", "Getting to Yes"],
    },
    {
        "id": "communication",
        "keywords": (
            "communication", "parler", "presentation", "pitch", "storytelling",
            "ecoute", "oser parler", "prise de parole",
        ),
        "answer": (
            "Une communication efficace suit trois temps : message clair (une idée principale), preuve "
            "(exemple ou chiffre) et appel à l'action. Écoutez activement en reformulant ce que l'autre a dit. "
            "Pour raconter une expérience, utilisez la structure STAR : situation, tâche, action, résultat."
        ),
        "tips": [
            "Préparez d'abord votre phrase de conclusion, puis construisez le chemin pour y arriver.",
            "Remplacez les détails par un exemple concret et un chiffre.",
            "Terminez toujours par une question ou une action claire.",
        ],
        "sources": ["Structuration STAR", "Écoute active"],
    },
    {
        "id": "oral",
        "keywords": (
            "parler en public", "prise de parole", "l oral", "a l oral", "presentation",
            "trac", "pitch", "oser parler", "confiant a l oral", "prendre la parole",
        ),
        "answer": (
            "Parler en public se prépare comme un entretien : une idée principale, une structure en 3 "
            "points, un exemple concret et une conclusion actionnable. Répétez à voix haute 2 à 3 fois, "
            "ralentissez, respirez par le ventre et regardez 3 personnes dans la salle. Le trac baisse avec "
            "la répétition et l'exposition progressive, pas avec l'évitement."
        ),
        "tips": [
            "Écrivez votre première phrase et votre dernière phrase : le reste suivra plus facilement.",
            "Une diapositive = une idée ; remplacez le texte par un chiffre ou un schéma.",
            "Avant de commencer, expirez lentement plus longtemps que vous n'inspirez.",
            "Filmez-vous 60 secondes : vous corrigerez plus vite que 10 conseils.",
        ],
        "role_tips": {
            "CANDIDAT": "Entraînez-vous à raconter 3 réalisations en 90 secondes chacune avec PrimeInterview.",
            "PRESTATAIRE": "Préparez un pitch de 30 secondes : problème du client, solution, preuve, prochaine étape.",
        },
        "sources": ["TED Talks — prise de parole", "Structuration STAR"],
    },
    {
        "id": "negociation",
        "keywords": (
            "negocier", "negociation", "negocier mon salaire", "augmentation",
            "contre offre", "batna", "marge", "remise",
        ),
        "answer": (
            "Négociez sur les intérêts, pas seulement sur les positions : que cherche vraiment l'autre partie "
            "(budget, délai, risque, reconnaissance) ? Préparez votre BATNA (votre meilleure alternative si "
            "aucun accord), votre fourchette et vos priorités. Écoutez, reformulez, puis proposez plusieurs "
            "options plutôt qu'un ultimatum."
        ),
        "tips": [
            "Fixez à l'avance votre plancher, votre cible et votre souhait idéal.",
            "Faites parler l'autre en premier quand c'est possible, puis justifiez votre demande par la valeur apportée.",
            "Après une offre, laissez un silence : il ouvre souvent la discussion.",
        ],
        "role_tips": {
            "CANDIDAT": "Pour le salaire, appuyez-vous sur les missions, vos résultats et une fourchette de marché, pas sur vos besoins personnels.",
            "PRESTATAIRE": "Défendez un prix par la valeur et le résultat, pas par le nombre d'heures.",
        },
        "sources": ["Getting to Yes (Fisher & Ury)", "Never Split the Difference (C. Voss)"],
    },
    {
        "id": "linkedin",
        "keywords": (
            "linkedin", "linkedln", "linked in", "profil linkedin", "reseau professionnel",
            "reseau pro", "titre linkedin", "publier sur linkedin",
        ),
        "answer": (
            "LinkedIn est le réseau professionnel de référence pour être trouvé par les recruteurs et les "
            "clients. Un profil qui convertit tient en cinq blocs : une photo nette, un titre avec le poste "
            "visé et 3 compétences clés, une section « À propos » qui dit à qui vous aidez et avec quel "
            "résultat, des expériences orientées réalisations chiffrées, puis des compétences validées. "
            "Ensuite, cherchez les offres avec des mots-clés métier, activez les alertes, et contactez les "
            "recruteurs avec un message court et personnalisé."
        ),
        "tips": [
            "Titre efficace : « Développeur Python / Django | Applications web et API » plutôt que « À la recherche d'opportunités ».",
            "Racontez 2 à 3 réalisations mesurables par expérience (ex. « réduction du temps de traitement de 30 % »).",
            "Publiez 1 à 2 fois par semaine un conseil ou un retour d'expérience utile à votre métier, puis commentez les publications de votre secteur.",
            "Pour une candidature : message de 3 lignes (pourquoi cette entreprise, la valeur que vous apportez, une question simple).",
            "Soignez la section « Open to work » et les mots-clés : les recruteurs filtrent par compétences et par ville.",
        ],
        "role_tips": {
            "CANDIDAT": "Copiez votre meilleur titre et vos réalisations dans votre profil Prime Job pour rester cohérent entre les deux plateformes.",
            "RECRUTEUR": "Publiez vos offres avec un titre clair, 4 à 6 compétences et une fourchette salariale : les candidats qualifiés postulent davantage.",
            "PRESTATAIRE": "Utilisez LinkedIn comme vitrine : études de cas courtes, avant/après et recommandations clients valent mieux qu'une liste de services.",
        },
        "sources": ["LinkedIn — bonnes pratiques de profil", "Personal branding"],
    },
    {
        "id": "personal_branding",
        "keywords": (
            "personal branding", "marque personnelle", "linkedin", "reseau",
            "networking", "visibilite", "reputation", "portfolio", "se faire connaitre",
        ),
        "answer": (
            "Votre marque personnelle, c'est la promesse que les autres retiennent de vous. Clarifiez "
            "votre expertise, votre public et la valeur que vous apportez, puis rendez-la visible avec "
            "régularité : profil soigné, réalisations concrètes et contenus utiles. La cohérence bat le volume."
        ),
        "tips": [
            "Écrivez votre promesse en une phrase : « J'aide [public] à [résultat] grâce à [expertise] ».",
            "Publiez 2 à 3 fois par semaine autour de 3 piliers de contenu maximum.",
            "Commentez et partagez avant de publier : le réseau se construit dans l'échange.",
        ],
        "role_tips": {
            "PRESTATAIRE": "Montrez des avant/après ou des études de cas : la preuve sociale vend mieux qu'une liste de compétences.",
            "CANDIDAT": "Optimisez votre titre LinkedIn avec le poste visé et 3 compétences clés.",
        },
        "sources": ["Start with Why (S. Sinek)", "Personal branding"],
    },
    {
        "id": "marketing_bases",
        "keywords": (
            "marketing", "4p", "7p", "mix marketing", "ciblage", "segmentation",
            "marche", "etude de marche", "offre commerciale",
        ),
        "answer": (
            "Le marketing commence par un choix : à qui je parle et quel problème je résous. Travaillez "
            "les 4P : Produit (la promesse), Prix (la valeur), Place (où l'on vous trouve) et Promotion "
            "(comment on le sait). Dans les services, ajoutez Personnes, Processus et Preuves matérielles."
        ),
        "tips": [
            "Décrivez votre client idéal en une page : problème, budget, critères de décision.",
            "Testez un seul canal avant d'en multiplier trois.",
            "Mesurez une seule chose au début : les demandes qualifiées.",
        ],
        "sources": ["Les 4P du marketing", "Marketing Management (P. Kotler)"],
    },
    {
        "id": "positionnement",
        "keywords": (
            "positionnement", "proposition de valeur", "valeur ajoutee", "difference de positionnement",
            "concurrence", "niche", "jobs to be done", "client ideal",
        ),
        "answer": (
            "Un bon positionnement répond à trois questions : pour qui, quel problème, et pourquoi vous "
            "plutôt qu'un autre. Appuyez-vous sur le « job to be done » : le client n'achète pas un service, "
            "il achète un résultat. Formulez une proposition de valeur courte, crédible et différenciante."
        ),
        "tips": [
            "Complétez : « Pour [client] qui [problème], je propose [solution] afin d'obtenir [résultat], contrairement à [alternative] ».",
            "Choisissez un segment assez étroit pour être référent, assez large pour vivre.",
            "Prouvez la différence avec un exemple concret, pas un adjectif.",
        ],
        "sources": ["Jobs to be Done (C. Christensen)", "Value Proposition Design"],
    },
    {
        "id": "contenu",
        "keywords": (
            "contenu", "reseaux sociaux", "instagram", "facebook", "tiktok",
            "publication", "community", "audience", "copywriting", "aida", "methode aida",
        ),
        "answer": (
            "Un contenu efficace attire (accroche), intéresse (valeur), convainc (preuve) et invite à agir "
            "(appel à l'action) — c'est la logique AIDA. Choisissez 3 piliers de contenu, un format principal "
            "et un rythme tenable. La régularité et l'utilité priment sur la perfection."
        ),
        "tips": [
            "Commencez par une accroche qui nomme le problème de votre audience.",
            "Un contenu = une idée = un appel à l'action.",
            "Réutilisez : une idée peut devenir un post, une vidéo courte et un message privé.",
        ],
        "sources": ["AIDA", "Content marketing"],
    },
    {
        "id": "vente",
        "keywords": (
            "vendre", "vente", "prospect", "prospection", "client", "objection",
            "closing", "conversion", "rendez-vous commercial",
        ),
        "answer": (
            "Vendre, c'est d'abord comprendre : posez des questions sur le problème, les enjeux et les "
            "critères de décision avant de présenter votre solution. Traitez les objections comme des "
            "demandes d'information, prouvez avec un cas concret, puis proposez une prochaine étape claire."
        ),
        "tips": [
            "Posez 3 questions avant de parler de votre offre.",
            "Préparez les 5 objections les plus fréquentes et une réponse factuelle pour chacune.",
            "Relancez 2 fois avec une valeur ajoutée, puis respectez le non.",
        ],
        "sources": ["SPIN Selling (N. Rackham)", "Influence (R. Cialdini)"],
    },
    {
        "id": "tarification",
        "keywords": (
            "tarification", "fixer mes prix", "combien facturer", "forfait",
            "tarif horaire", "pricing", "marge", "cout de revient",
        ),
        "answer": (
            "Trois approches se complètent : le coût (ce que cela vous coûte), le marché (ce que les clients "
            "paient) et la valeur (ce que le client gagne). Pour un service, proposez un forfait pour un "
            "résultat clair, un tarif horaire pour l'accompagnement et un devis pour le sur-mesure."
        ),
        "tips": [
            "Calculez votre taux horaire minimal : charges + temps non facturé + marge.",
            "Créez 3 offres (essentiel, recommandé, premium) pour guider le choix.",
            "Augmentez le prix avec la preuve de valeur, pas avec la promesse.",
        ],
        "sources": ["Value-based pricing", "The Lean Startup (E. Ries)"],
    },
    {
        "id": "fidelisation",
        "keywords": (
            "fidelisation", "fideliser", "retenir les clients", "satisfaction",
            "nps", "experience client", "renouvellement", "abandon",
        ),
        "answer": (
            "Fidéliser coûte moins cher que conquérir. Soignez l'onboarding (les premiers jours décident), "
            "mesurez la satisfaction avec une question simple (NPS) et recontactez les clients inactifs avec "
            "une valeur concrète. Un client satisfait bien suivi devient votre meilleur commercial."
        ),
        "tips": [
            "Appelez chaque nouveau client dans les 48 heures.",
            "Demandez une recommandation après un résultat livré, pas avant.",
            "Relancez les clients inactifs avec une amélioration ou un conseil utile.",
        ],
        "sources": ["Customer experience", "NPS (F. Reichheld)"],
    },
    {
        "id": "management",
        "keywords": (
            "manager", "management", "equipe", "leadership", "chef d equipe",
            "encadrer", "collaborateur", "reunion", "1 on 1", "point individuel",
        ),
        "answer": (
            "Un bon manager rend le travail clair et possible : objectifs explicites, rôles définis, "
            "ressources et marges de manœuvre. Créez un rituel de point individuel régulier, donnez du "
            "feedback rapidement et protégez l'équipe des priorités contradictoires. La confiance se "
            "construit par la cohérence entre ce que vous dites et ce que vous faites."
        ),
        "tips": [
            "Un point individuel de 20 à 30 minutes toutes les 1 à 2 semaines.",
            "Commencez chaque réunion par une décision attendue et terminez par des actions datées.",
            "Donnez du feedback sur les faits et l'impact, jamais sur la personne.",
        ],
        "role_tips": {
            "RECRUTEUR": "Partagez les critères de succès d'un poste dès le premier jour : l'ambiguïté coûte cher.",
            "ADMIN": "Mesurez la charge de l'équipe avant d'ajouter une priorité.",
        },
        "sources": ["The Manager's Path (C. Fournier)", "High Output Management (A. Grove)"],
    },
    {
        "id": "delegation",
        "keywords": (
            "deleguer", "delegation", "confier", "responsabiliser", "autonomie",
            "micro management", "micromanagement",
        ),
        "answer": (
            "Déléguez un résultat, pas une liste de tâches. Choisissez la bonne personne, expliquez le "
            "pourquoi, définissez le niveau d'autonomie et les points de contrôle, puis laissez faire. "
            "Un désaccord de méthode n'est pas un échec si le résultat et les délais sont respectés."
        ),
        "tips": [
            "Formulez : « Tu es responsable de [résultat] pour [échéance], avec [moyens]. On se revoit à [jalon]. »",
            "Adaptez l'autonomie à l'expérience : directive au début, délégation ensuite.",
            "Contrôlez les jalons, pas chaque geste.",
        ],
        "sources": ["Turn the Ship Around (D. Marquet)", "Délégation"],
    },
    {
        "id": "feedback",
        "keywords": (
            "feedback", "retour", "critique", "recadrer", "feliciter",
            "evaluation", "entretien annuel", "sbi",
        ),
        "answer": (
            "Un feedback utile est spécifique, rapide et orienté vers l'action. Utilisez SBI : Situation, "
            "Comportement observé, Impact. Terminez par une question ou une demande claire. Le feedback "
            "positif doit être aussi précis que le feedback correctif."
        ),
        "tips": [
            "Parlez de faits observables, pas d'intentions supposées.",
            "Faites du feedback à chaud, pas six mois plus tard.",
            "Demandez à l'autre comment il ou elle voit la situation avant de conclure.",
        ],
        "sources": ["Radical Candor (K. Scott)", "Modèle SBI"],
    },
    {
        "id": "recrutement",
        "keywords": (
            "recrutement", "recruter", "entretien de recrutement", "grille d evaluation",
            "scorecard", "culture fit", "sourcing", "annonce",
        ),
        "answer": (
            "Structurez le recrutement : définissez 4 à 6 critères de succès, posez les mêmes questions "
            "à tous les candidats et notez les réponses sur une grille. Évaluez des comportements passés "
            "(méthode STAR) plutôt que des impressions. La diversité des profils enrichit l'équipe."
        ),
        "tips": [
            "Écrivez la grille d'évaluation avant de recevoir les candidats.",
            "Une question = un critère ; notez de 1 à 5 avec un exemple à l'appui.",
            "Vérifiez la motivation et la logique de parcours, pas seulement les diplômes.",
        ],
        "sources": ["Work Rules! (L. Bock)", "Entretien structuré"],
    },
    {
        "id": "contrats",
        "keywords": (
            "cdd", "cdi", "contrat de travail", "contrat", "periode d essai", "essai",
            "interim", "temps plein", "temps partiel", "alternance", "professionnalisation",
        ),
        "answer": (
            "Le CDI est la forme stable : durée indéterminée, fin encadrée par la loi et préavis selon "
            "l'ancienneté. Le CDD répond à un besoin temporaire : il doit être écrit, justifié et comporte "
            "une date de fin (ou une durée minimale) ; il peut être renouvelé dans les limites prévues. "
            "Le stage est un contrat de formation avec une gratification éventuelle, l'alternance combine "
            "école et entreprise, et le freelancing est une prestation de service indépendante. Vérifiez "
            "toujours la période d'essai, la rémunération, les horaires et la clause de fin avant de signer."
        ),
        "tips": [
            "Lisez la période d'essai et le préavis : ce sont les clauses qui coûtent le plus cher en cas d'erreur.",
            "Un CDD doit préciser le motif du recours et sa date de fin : refusez un CDD flou.",
            "Comparez le salaire brut, les avantages et les frais de déplacement, pas seulement le net annoncé.",
            "Conservez toujours une copie signée du contrat et des avenants.",
        ],
        "role_tips": {
            "CANDIDAT": "En entretien, demandez le type de contrat, la durée, la période d'essai et les perspectives : cela montre votre sérieux.",
            "RECRUTEUR": "Indiquez clairement le type de contrat sur l'offre : vous réduisez les candidatures hors sujet et les négociations tardives.",
        },
        "sources": ["Code du travail — contrats", "Droit du travail camerounais"],
    },
    {
        "id": "projet",
        "keywords": (
            "projet", "gestion de projet", "planning", "jalon", "risque",
            "agile", "scrum", "kanban", "retard", "livrable",
        ),
        "answer": (
            "Pilotez un projet par le résultat attendu, le périmètre et les jalons. Découpez en livrables "
            "courts, visualisez le flux (Kanban) et identifiez tôt les risques avec un plan de réponse. "
            "Mieux vaut un périmètre réduit livré à temps qu'un projet parfait jamais terminé."
        ),
        "tips": [
            "Écrivez la définition de « terminé » avant de commencer.",
            "Un jalon = une décision ou un livrable vérifiable, pas une réunion.",
            "Tenez un registre des risques : probabilité, impact, responsable, action.",
        ],
        "sources": ["Scrum", "Kanban", "The Lean Startup (E. Ries)"],
    },
    {
        "id": "decision",
        "keywords": (
            "decision", "decider", "choisir", "arbitrage", "matrice",
            "pre mortem", "option", "doute professionnel",
        ),
        "answer": (
            "Distinguez les décisions réversibles (décidez vite, testez) des irréversibles (ralentissez, "
            "documentez). Clarifiez les critères, listez 2 à 3 options, évaluez le pire scénario et "
            "faites un pré-mortem : « si cela échoue dans 6 mois, pourquoi ? ». Décider, c'est choisir "
            "et assumer les conséquences."
        ),
        "tips": [
            "Écrivez les critères avant de comparer les options.",
            "Fixez une date limite de décision pour éviter l'analyse infinie.",
            "Notez la décision et la raison : vous apprendrez de vos arbitrages.",
        ],
        "sources": ["Thinking, Fast and Slow (D. Kahneman)", "Pré-mortem (G. Klein)"],
    },
    {
        "id": "conflit",
        "keywords": (
            "conflit", "dispute", "tension", "desaccord", "mediation",
            "relation difficile", "colere",
        ),
        "answer": (
            "Traitez le problème, pas la personne. Commencez par les faits et les intérêts de chacun, "
            "reformulez pour vérifier la compréhension, puis cherchez une solution qui répond aux besoins "
            "essentiels. Si les émotions sont trop fortes, proposez une pause et reprenez à froid."
        ),
        "tips": [
            "Utilisez « je constate…, j'ai besoin de…, je propose… ».",
            "Séparez la personne du problème et les positions des intérêts.",
            "Concluez par un accord écrit : qui fait quoi, quand, comment.",
        ],
        "sources": ["Getting to Yes (Fisher & Ury)", "Communication non violente (M. Rosenberg)"],
    },
    {
        "id": "changement",
        "keywords": (
            "changement", "transformation", "reforme", "adhesion", "resistance",
            "conduite du changement", "nouvelle organisation",
        ),
        "answer": (
            "Un changement réussit quand il est compris, désirable et faisable. Créez un sentiment d'urgence, "
            "formez une coalition, clarifiez la vision, montrez des victoires rapides et ancrez les nouveaux "
            "comportements. Communiquez plus que vous ne le pensez nécessaire, et écoutez les résistances : "
            "elles signalent souvent un vrai risque."
        ),
        "tips": [
            "Expliquez le « pourquoi » avant le « comment ».",
            "Identifiez 2 quick wins mesurables dans les 30 premiers jours.",
            "Donnez aux équipes un rôle actif dans la mise en œuvre.",
        ],
        "sources": ["Leading Change (J. Kotter)", "Switch (C. & D. Heath)"],
    },
    {
        "id": "budget",
        "keywords": (
            "budget", "epargne", "depenses", "finances personnelles", "tresorerie",
            "cash flow", "rentabilite",
        ),
        "answer": (
            "Un budget simple tient en trois blocs : besoins, envies, épargne. Suivez vos entrées et "
            "sorties pendant un mois, réduisez les dépenses à faible valeur et automatisez l'épargne. "
            "Pour une activité, surveillez la trésorerie chaque semaine : une marge positive peut cacher "
            "un manque de cash."
        ),
        "tips": [
            "Règle 50/30/20 : 50 % besoins, 30 % envies, 20 % épargne (à adapter).",
            "Séparez compte professionnel et personnel.",
            "Anticipez 2 à 3 mois de charges fixes en réserve.",
        ],
        "sources": ["Budget 50/30/20", "Lean Startup (E. Ries)"],
    },
]


def match_knowledge(question: str, role: str = "") -> dict | None:
    """Retourne une réponse de coaching si la question correspond à un thème connu."""
    q = _normalize(question)
    if len(q) < 4:
        return None

    best_topic = None
    best_score = 0
    for topic in KNOWLEDGE_TOPICS:
        score = 0
        for keyword in topic["keywords"]:
            if _has(q, keyword):
                if " " in keyword or len(keyword) >= 7:
                    score += 2
                else:
                    score += 1
        if score > best_score:
            best_score = score
            best_topic = topic

    if best_topic is None or best_score == 0:
        return None

    tips = list(best_topic["tips"])
    role_tip = best_topic.get("role_tips", {}).get(role)
    if role_tip:
        tips.insert(0, role_tip)
    if best_topic.get("sources"):
        tips.append("Principes inspirés de : " + ", ".join(best_topic["sources"]) + ".")

    return {
        "answer": best_topic["answer"],
        "tips": tips[:5],
    }
