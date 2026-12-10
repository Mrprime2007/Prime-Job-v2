"""Référentiel des familles de métiers utilisées par PrimeCV et PrimeLettre.

Chaque famille décrit le vocabulaire, les compétences attendues, les outils,
les verbes d'action et les sections pertinentes pour un métier donné. Cela
permet de produire des CV réellement différents selon le poste visé (un
enseignant, un développeur ou un infirmier n'ont ni les mêmes compétences,
ni les mêmes rubriques, ni les mêmes mots-clés ATS).

Ajouter une famille = ajouter une entrée dans JOB_FAMILIES. Aucune autre
modification n'est nécessaire : la détection et la génération sont pilotées
par ces données.
"""

from .primematch import normalize_token

JOB_FAMILIES: dict[str, dict] = {
    "enseignement": {
        "label": "Enseignement & Formation",
        "keywords": [
            "enseignant", "enseignante", "professeur", "professeure", "formateur",
            "formatrice", "instituteur", "institutrice", "pedagogie", "education",
            "ecole", "college", "lycee", "universite", "cours", "mathematiques",
            "francais", "histoire", "geographie", "sciences", "physique", "chimie",
            "philosophie", "anglais", "primaire", "secondaire", "educateur",
            "didactique", "scolarite", "eleves", "etudiants",
        ],
        "titles": [
            "Enseignant", "Enseignante", "Professeur des écoles", "Formateur",
            "Formatrice", "Responsable pédagogique",
        ],
        "competencies": [
            "Conception de programmes pédagogiques",
            "Gestion de classe et discipline positive",
            "Évaluation des apprentissages",
            "Pédagogie différenciée",
            "Ingénierie de formation",
            "Animation de groupes et ateliers",
            "Conception de supports pédagogiques",
            "Suivi individualisé des apprenants",
            "Évaluation par compétences",
            "Intégration du numérique éducatif",
            "Communication avec les familles",
            "Planification annuelle et séquentielle",
        ],
        "tools": [
            "Google Classroom", "Moodle", "Microsoft Teams", "Kahoot!",
            "Canva", "PowerPoint", "Pronote", "Tableau interactif",
        ],
        "soft_skills": [
            "Pédagogie", "Patience", "Écoute active", "Adaptabilité",
            "Autorité bienveillante", "Sens de l'organisation",
        ],
        "action_verbs": [
            "conçu", "animé", "encadré", "évalué", "adapté", "coordonné",
            "formé", "accompagné", "structuré", "diffusé",
        ],
        "ats_keywords": [
            "pédagogie", "programme", "évaluation", "classe", "élèves",
            "formation", "curriculum", "didactique", "apprentissage",
            "ingénierie pédagogique",
        ],
        "certifications": [
            "Certification en ingénierie de formation (ex. CFF)",
            "Formation en pédagogie différenciée",
            "Certification numérique éducatif (Google for Education)",
            "Attestation de secourisme / premiers secours",
        ],
        "section_titles": {
            "skills": "Compétences pédagogiques",
            "experience": "Expérience d'enseignement",
            "education": "Formation & diplômes",
        },
        "pitch": (
            "Pédagogue structuré(e), je conçois des séquences claires et "
            "progressives qui favorisent la réussite de tous les apprenants."
        ),
        "value": (
            "Créer un cadre d'apprentissage exigeant et bienveillant, où chaque "
            "élève progresse à son rythme."
        ),
    },
    "informatique": {
        "label": "Informatique & Numérique",
        "keywords": [
            "developpeur", "developpeuse", "developpement", "logiciel", "software",
            "ingenieur", "web", "mobile", "fullstack", "full-stack", "backend",
            "frontend", "data", "donnees", "devops", "cloud", "cybersecurite",
            "securite", "reseau", "reseaux", "systeme", "support", "analyste",
            "programmeur", "intelligence artificielle", "ia", "machine learning",
            "python", "java", "javascript", "react", "django", "sql",
        ],
        "titles": [
            "Développeur", "Développeuse", "Ingénieur logiciel",
            "Ingénieur DevOps", "Data Analyst", "Administrateur systèmes et réseaux",
        ],
        "competencies": [
            "Développement web et applicatif",
            "Conception d'API REST",
            "Modélisation et optimisation de bases de données",
            "Tests automatisés et qualité logicielle",
            "Gestion de versions avec Git",
            "Déploiement et intégration continue (CI/CD)",
            "Sécurité applicative et bonnes pratiques",
            "Architecture logicielle",
            "Travail en méthode Agile / Scrum",
            "Documentation technique",
            "Résolution d'incidents et support technique",
            "Veille technologique",
        ],
        "tools": [
            "Python", "JavaScript / TypeScript", "React", "Next.js", "Django",
            "PostgreSQL", "Docker", "Git / GitHub", "Linux", "AWS",
        ],
        "soft_skills": [
            "Rigueur", "Résolution de problèmes", "Travail en équipe",
            "Autonomie", "Curiosité technique", "Communication",
        ],
        "action_verbs": [
            "développé", "conçu", "déployé", "optimisé", "automatisé",
            "maintenu", "refactorisé", "intégré", "sécurisé", "documenté",
        ],
        "ats_keywords": [
            "développement", "API", "base de données", "tests", "Git",
            "CI/CD", "Agile", "architecture", "performance", "sécurité",
        ],
        "certifications": [
            "Certification cloud (AWS, Azure ou Google Cloud)",
            "Certification Scrum Master / Product Owner",
            "Certification cybersécurité (CompTIA Security+, CEH)",
            "Portfolio de projets en ligne (GitHub)",
        ],
        "section_titles": {
            "skills": "Compétences techniques",
            "experience": "Expérience professionnelle",
            "education": "Formation & diplômes",
        },
        "pitch": (
            "Je transforme des besoins métier en solutions techniques fiables, "
            "testées et maintenables, avec une attention particulière à la performance."
        ),
        "value": (
            "Livrer des produits numériques robustes, documentés et évolutifs, "
            "au service des utilisateurs et des objectifs de l'entreprise."
        ),
    },
    "sante": {
        "label": "Santé & Soins",
        "keywords": [
            "infirmier", "infirmiere", "medecin", "docteur", "sage-femme",
            "pharmacien", "pharmacienne", "laboratoire", "aide-soignant",
            "sante", "soins", "clinique", "hopital", "medical", "medicale",
            "kinesitherapeute", "dentiste", "pediatrie", "urgences", "bloc",
            "patient", "patients", "paramedical",
        ],
        "titles": [
            "Infirmier", "Infirmière", "Médecin", "Sage-femme", "Pharmacien",
            "Technicien de laboratoire",
        ],
        "competencies": [
            "Soins infirmiers et surveillance clinique",
            "Prise en charge du patient",
            "Application des protocoles d'hygiène et de sécurité",
            "Gestion des urgences et premiers secours",
            "Tenue du dossier médical",
            "Éducation thérapeutique du patient",
            "Travail en équipe pluridisciplinaire",
            "Gestion des stocks de médicaments et dispositifs",
            "Stérilisation et prévention des infections",
            "Accueil et accompagnement des familles",
        ],
        "tools": [
            "Dossier patient informatisé", "Tensiomètre", "Oxymètre",
            "Matériel de perfusion", "Registre de soins", "EPI",
        ],
        "soft_skills": [
            "Empathie", "Sang-froid", "Rigueur", "Discrétion",
            "Résistance au stress", "Esprit d'équipe",
        ],
        "action_verbs": [
            "assuré", "administré", "surveillé", "accompagné", "appliqué",
            "coordonné", "formé", "orienté", "consigné", "prévenu",
        ],
        "ats_keywords": [
            "soins", "patients", "protocoles", "hygiène", "urgences",
            "dossier médical", "équipe pluridisciplinaire", "prévention",
            "surveillance clinique",
        ],
        "certifications": [
            "Diplôme d'État / autorisation d'exercice",
            "Formation aux gestes de premiers secours (PSC1)",
            "Formation en hygiène hospitalière",
            "Formation en gestion des urgences",
        ],
        "section_titles": {
            "skills": "Compétences cliniques et soignantes",
            "experience": "Expérience en soins",
            "education": "Diplômes & autorisations d'exercice",
        },
        "pitch": (
            "Professionnel(le) de santé engagé(e), j'allie rigueur clinique et "
            "qualité de la relation patient pour des soins sûrs et humains."
        ),
        "value": (
            "Garantir des soins conformes aux protocoles, tout en préservant "
            "la dignité et le confort de chaque patient."
        ),
    },
    "commerce": {
        "label": "Commerce, Vente & Relation client",
        "keywords": [
            "commercial", "commerciale", "vendeur", "vendeuse", "vente", "ventes",
            "business developer", "account manager", "retail", "boutique",
            "client", "clientele", "relation client", "conseiller", "conseillere",
            "charge de clientele", "prospection", "negociation", "caisse",
        ],
        "titles": [
            "Commercial", "Commerciale", "Conseiller de vente",
            "Business Developer", "Responsable de clientèle",
        ],
        "competencies": [
            "Prospection et développement du portefeuille clients",
            "Négociation commerciale",
            "Conseil et vente additionnelle",
            "Fidélisation et suivi de la relation client",
            "Gestion des devis et des relances",
            "Atteinte des objectifs de chiffre d'affaires",
            "Analyse des besoins clients",
            "Tenue de caisse et gestion des encaissements",
            "Merchandising et mise en rayon",
            "Reporting commercial",
        ],
        "tools": [
            "CRM (HubSpot, Salesforce)", "Excel", "Sage", "LinkedIn",
            "WhatsApp Business", "Terminal de paiement",
        ],
        "soft_skills": [
            "Sens du contact", "Persuasion", "Écoute active", "Ténacité",
            "Orientation résultat", "Esprit d'équipe",
        ],
        "action_verbs": [
            "développé", "négocié", "fidélisé", "conseillé", "prospecté",
            "atteint", "augmenté", "suivi", "conquis", "encadré",
        ],
        "ats_keywords": [
            "vente", "prospection", "négociation", "clientèle", "CRM",
            "chiffre d'affaires", "fidélisation", "objectifs", "relation client",
        ],
        "certifications": [
            "Formation en techniques de vente",
            "Certification CRM (HubSpot / Salesforce)",
            "Formation en négociation commerciale",
            "Permis de conduire (si terrain)",
        ],
        "section_titles": {
            "skills": "Compétences commerciales",
            "experience": "Expérience commerciale",
            "education": "Formation & diplômes",
        },
        "pitch": (
            "Orienté(e) résultats et relation client, je transforme les besoins "
            "en solutions concrètes et en opportunités commerciales durables."
        ),
        "value": (
            "Développer le chiffre d'affaires tout en construisant une relation "
            "de confiance durable avec chaque client."
        ),
    },
    "marketing": {
        "label": "Marketing & Communication",
        "keywords": [
            "marketing", "communication", "community manager", "seo", "contenu",
            "redaction", "reseaux sociaux", "brand", "marque", "publicite",
            "digital", "campagne", "evenementiel", "relations presse", "copywriter",
        ],
        "titles": [
            "Chargé(e) de marketing digital", "Community Manager",
            "Chargé(e) de communication", "Content Manager",
            "Responsable marketing",
        ],
        "competencies": [
            "Élaboration de stratégies marketing digital",
            "Gestion des réseaux sociaux et community management",
            "Rédaction de contenus web et print",
            "Optimisation du référencement (SEO/SEA)",
            "Pilotage de campagnes publicitaires",
            "Analyse des performances (KPI, analytics)",
            "Création de supports de communication",
            "Organisation d'événements et de lancements",
            "Gestion de la marque et de l'e-réputation",
            "Veille concurrentielle",
        ],
        "tools": [
            "Google Analytics", "Meta Business Suite", "Canva", "Mailchimp",
            "WordPress", "SEMrush", "Hootsuite", "Figma",
        ],
        "soft_skills": [
            "Créativité", "Sens de la communication", "Rigueur",
            "Autonomie", "Curiosité", "Gestion de projet",
        ],
        "action_verbs": [
            "conçu", "lancé", "animé", "rédigé", "optimisé", "piloté",
            "analysé", "développé", "coordonné", "mesuré",
        ],
        "ats_keywords": [
            "marketing digital", "SEO", "réseaux sociaux", "campagnes",
            "contenu", "KPI", "communication", "community management",
            "e-réputation",
        ],
        "certifications": [
            "Certification Google Analytics",
            "Certification Google Ads",
            "Certification HubSpot Inbound Marketing",
            "Formation SEO / content marketing",
        ],
        "section_titles": {
            "skills": "Compétences marketing & communication",
            "experience": "Expérience marketing",
            "education": "Formation & diplômes",
        },
        "pitch": (
            "Créatif(ve) et analytique, je conçois des campagnes qui attirent, "
            "engagent et convertissent les audiences visées."
        ),
        "value": (
            "Faire rayonner la marque et générer des résultats mesurables grâce "
            "à des contenus pertinents et des campagnes bien pilotées."
        ),
    },
    "finance": {
        "label": "Finance, Comptabilité & Audit",
        "keywords": [
            "comptable", "comptabilite", "finance", "financier", "audit",
            "auditeur", "controle de gestion", "tresorerie", "fiscalite",
            "banque", "assurance", "analyste financier", "paie", "budget",
            "bilan", "caisse", "expert-comptable",
        ],
        "titles": [
            "Comptable", "Assistant(e) comptable", "Auditeur",
            "Contrôleur de gestion", "Analyste financier",
        ],
        "competencies": [
            "Tenue de la comptabilité générale et analytique",
            "Élaboration des états financiers",
            "Déclarations fiscales et sociales",
            "Contrôle budgétaire et suivi des écarts",
            "Gestion de la trésorerie",
            "Audit interne et conformité",
            "Rapprochements bancaires",
            "Gestion de la paie",
            "Analyse de rentabilité",
            "Reporting financier",
        ],
        "tools": [
            "Sage Comptabilité", "Excel avancé", "ERP (Odoo, SAP)",
            "QuickBooks", "Power BI", "Logiciel de paie",
        ],
        "soft_skills": [
            "Rigueur", "Discrétion", "Sens de l'analyse", "Fiabilité",
            "Organisation", "Intégrité",
        ],
        "action_verbs": [
            "tenu", "élaboré", "contrôlé", "analysé", "fiabilisé",
            "optimisé", "déclaré", "audité", "suivi", "réduit",
        ],
        "ats_keywords": [
            "comptabilité", "états financiers", "fiscalité", "budget",
            "trésorerie", "audit", "reporting", "Sage", "conformité",
        ],
        "certifications": [
            "Certification en comptabilité (Sage / Odoo)",
            "Formation IFRS",
            "Certification contrôle de gestion",
            "Formation fiscalité locale",
        ],
        "section_titles": {
            "skills": "Compétences comptables & financières",
            "experience": "Expérience comptable et financière",
            "education": "Formation & diplômes",
        },
        "pitch": (
            "Rigoureux(se) et fiable, je produis des états financiers justes et "
            "j'éclaire les décisions grâce à une analyse claire des chiffres."
        ),
        "value": (
            "Sécuriser les comptes, respecter les obligations légales et fournir "
            "une vision financière fiable aux dirigeants."
        ),
    },
    "ingenierie": {
        "label": "Ingénierie, BTP & Industrie",
        "keywords": [
            "ingenieur", "ingenieure", "genie civil", "btp", "chantier",
            "construction", "mecanique", "electrique", "electromecanique",
            "industrie", "industriel", "maintenance", "production", "qualite",
            "hse", "topographe", "architecte", "batiment", "travaux publics",
        ],
        "titles": [
            "Ingénieur", "Ingénieure", "Conducteur de travaux",
            "Ingénieur maintenance", "Responsable production",
        ],
        "competencies": [
            "Conduite et suivi de chantiers",
            "Lecture et production de plans techniques",
            "Dimensionnement et calculs d'ingénierie",
            "Planification et coordination des travaux",
            "Contrôle qualité et respect des normes",
            "Gestion de la sécurité sur site (HSE)",
            "Maintenance préventive et curative",
            "Gestion des approvisionnements et des coûts",
            "Rédaction de rapports techniques",
            "Encadrement d'équipes techniques",
        ],
        "tools": [
            "AutoCAD", "Revit", "MS Project", "Excel", "SAP",
            "Instrumentation de mesure", "Normes ISO",
        ],
        "soft_skills": [
            "Rigueur", "Leadership", "Résolution de problèmes",
            "Sens de l'organisation", "Réactivité", "Travail en équipe",
        ],
        "action_verbs": [
            "conçu", "supervisé", "coordonné", "dimensionné", "planifié",
            "contrôlé", "optimisé", "réalisé", "encadré", "sécurisé",
        ],
        "ats_keywords": [
            "chantier", "plans", "normes", "HSE", "maintenance",
            "planification", "qualité", "ingénierie", "coordination",
        ],
        "certifications": [
            "Certification HSE / sécurité chantier",
            "Formation AutoCAD / Revit",
            "Certification gestion de projet (PMP / PRINCE2)",
            "Habilitation électrique (si applicable)",
        ],
        "section_titles": {
            "skills": "Compétences techniques & ingénierie",
            "experience": "Expérience technique",
            "education": "Formation & diplômes d'ingénieur",
        },
        "pitch": (
            "Ingénieur(e) de terrain, je pilote des projets techniques en "
            "conciliant délais, qualité, sécurité et maîtrise des coûts."
        ),
        "value": (
            "Livrer des ouvrages et installations conformes, sûrs et durables, "
            "dans le respect des délais et des budgets."
        ),
    },
    "logistique": {
        "label": "Logistique, Transport & Achats",
        "keywords": [
            "logistique", "transport", "supply chain", "achats", "acheteur",
            "approvisionnement", "magasinier", "magasin", "entrepot", "stock",
            "stocks", "douane", "transitaire", "chauffeur", "livraison",
            "planificateur", "inventaire",
        ],
        "titles": [
            "Responsable logistique", "Gestionnaire de stocks",
            "Acheteur", "Chef de transport", "Magasinier",
        ],
        "competencies": [
            "Gestion des stocks et des inventaires",
            "Planification des approvisionnements",
            "Organisation des flux et des livraisons",
            "Négociation et suivi des fournisseurs",
            "Optimisation des coûts logistiques",
            "Gestion d'entrepôt et de la manutention",
            "Suivi des expéditions et des douanes",
            "Planification des tournées de transport",
            "Respect des procédures de sécurité",
            "Reporting et indicateurs de performance",
        ],
        "tools": [
            "ERP logistique (Odoo, SAP)", "WMS", "Excel",
            "Système de géolocalisation", "Chariot élévateur",
        ],
        "soft_skills": [
            "Organisation", "Réactivité", "Rigueur", "Négociation",
            "Gestion du stress", "Sens du service",
        ],
        "action_verbs": [
            "géré", "planifié", "optimisé", "coordonné", "négocié",
            "réduit", "organisé", "suivi", "approvisionné", "livré",
        ],
        "ats_keywords": [
            "logistique", "stocks", "approvisionnement", "achats",
            "transport", "entrepôt", "livraison", "fournisseurs",
            "supply chain",
        ],
        "certifications": [
            "Certification en supply chain (CSCP / APICS)",
            "Formation WMS / ERP logistique",
            "Certification en achats",
            "Habilitation chariot élévateur",
        ],
        "section_titles": {
            "skills": "Compétences logistiques & achats",
            "experience": "Expérience logistique",
            "education": "Formation & diplômes",
        },
        "pitch": (
            "Organisé(e) et réactif(ve), j'optimise les flux de marchandises "
            "pour livrer à temps, au meilleur coût et en toute sécurité."
        ),
        "value": (
            "Fiabiliser la chaîne d'approvisionnement et réduire les coûts "
            "logistiques tout en garantissant la satisfaction des clients."
        ),
    },
    "hotellerie": {
        "label": "Hôtellerie, Restauration & Tourisme",
        "keywords": [
            "hotel", "hotelier", "restauration", "restaurant", "tourisme",
            "cuisinier", "cuisine", "serveur", "serveuse", "receptionniste",
            "accueil", "hebergement", "agence de voyage", "guide", "barman",
            "gouvernante", "room service",
        ],
        "titles": [
            "Réceptionniste", "Chef de rang", "Cuisinier",
            "Responsable d'hébergement", "Agent de voyage",
        ],
        "competencies": [
            "Accueil et prise en charge des clients",
            "Gestion des réservations et du planning",
            "Service en salle et gestion des commandes",
            "Préparation et présentation des plats",
            "Respect des normes d'hygiène (HACCP)",
            "Gestion de la caisse et facturation",
            "Entretien et préparation des chambres",
            "Traitement des réclamations clients",
            "Connaissance des produits touristiques",
            "Travail en équipe et polyvalence",
        ],
        "tools": [
            "Logiciel de réservation (PMS)", "Terminal de caisse",
            "Excel", "Booking.com", "Matériel de cuisine professionnel",
        ],
        "soft_skills": [
            "Sens du service", "Amabilité", "Résistance au stress",
            "Rapidité", "Esprit d'équipe", "Présentation soignée",
        ],
        "action_verbs": [
            "accueilli", "servi", "préparé", "géré", "coordonné",
            "conseillé", "résolu", "supervisé", "organisé", "fidélisé",
        ],
        "ats_keywords": [
            "accueil", "service client", "réservation", "hygiène",
            "restauration", "tourisme", "caisse", "réclamations",
            "HACCP",
        ],
        "certifications": [
            "Formation hygiène HACCP",
            "Certification service en salle",
            "Formation accueil clients",
            "Permis B (si déplacements)",
        ],
        "section_titles": {
            "skills": "Compétences service & accueil",
            "experience": "Expérience en hôtellerie / restauration",
            "education": "Formation & diplômes",
        },
        "pitch": (
            "Professionnel(le) de l'accueil, je fais vivre une expérience client "
            "fluide, chaleureuse et irréprochable à chaque étape."
        ),
        "value": (
            "Offrir un service de qualité qui fidélise les clients et valorise "
            "l'image de l'établissement."
        ),
    },
    "rh": {
        "label": "Ressources Humaines",
        "keywords": [
            "ressources humaines", "rh", "recrutement", "recruteur", "paie",
            "talent", "formation", "gestion du personnel", "administration du personnel",
            "sirh", "social", "contrat de travail",
        ],
        "titles": [
            "Chargé(e) de ressources humaines", "Recruteur", "Gestionnaire de paie",
            "Responsable RH", "Chargé(e) de formation",
        ],
        "competencies": [
            "Recrutement et sélection des candidats",
            "Administration du personnel et gestion des contrats",
            "Gestion de la paie et des déclarations sociales",
            "Élaboration et suivi du plan de formation",
            "Gestion des entretiens annuels et de la performance",
            "Dialogue social et relations avec les représentants",
            "Application du droit du travail",
            "Gestion des absences et des congés",
            "Onboarding et intégration des nouveaux collaborateurs",
            "Reporting RH et tableaux de bord",
        ],
        "tools": [
            "SIRH", "Excel", "Logiciel de paie", "LinkedIn Recruiter",
            "ATS", "Google Workspace",
        ],
        "soft_skills": [
            "Écoute", "Discrétion", "Organisation", "Communication",
            "Diplomatie", "Sens de la confidentialité",
        ],
        "action_verbs": [
            "recruté", "géré", "accompagné", "formé", "administré",
            "déployé", "négocié", "structuré", "piloté", "conseillé",
        ],
        "ats_keywords": [
            "recrutement", "paie", "droit du travail", "formation",
            "SIRH", "contrats", "onboarding", "performance",
            "relations sociales",
        ],
        "certifications": [
            "Certification en gestion de la paie",
            "Formation droit du travail",
            "Certification SIRH",
            "Formation recrutement par compétences",
        ],
        "section_titles": {
            "skills": "Compétences RH",
            "experience": "Expérience en ressources humaines",
            "education": "Formation & diplômes",
        },
        "pitch": (
            "Humaniste et structuré(e), j'accompagne les collaborateurs et "
            "sécurise les processus RH au service de la performance collective."
        ),
        "value": (
            "Attirer, intégrer et fidéliser les talents dans un cadre social "
            "équilibré et conforme à la réglementation."
        ),
    },
    "droit": {
        "label": "Droit & Juridique",
        "keywords": [
            "juriste", "avocat", "avocate", "droit", "juridique", "conformite",
            "notaire", "contentieux", "contrats", "legal", "compliance",
            "paralegal", "clerc", "litige",
        ],
        "titles": [
            "Juriste", "Assistant(e) juridique", "Avocat",
            "Chargé(e) de conformité", "Clerc de notaire",
        ],
        "competencies": [
            "Rédaction et analyse de contrats",
            "Veille juridique et réglementaire",
            "Gestion des contentieux et des litiges",
            "Conseil juridique aux directions",
            "Conformité et prévention des risques",
            "Rédaction d'actes et de conclusions",
            "Recherche documentaire juridique",
            "Négociation et médiation",
            "Gestion des dossiers et des échéances",
            "Protection des données (RGPD)",
        ],
        "tools": [
            "Bases juridiques (Légifrance, Juricaf)", "Excel",
            "Logiciel de gestion de dossiers", "Outlook", "Word",
        ],
        "soft_skills": [
            "Rigueur", "Esprit d'analyse", "Discrétion", "Argumentation",
            "Confidentialité", "Sens de l'éthique",
        ],
        "action_verbs": [
            "rédigé", "analysé", "conseillé", "négocié", "défendu",
            "sécurisé", "veillé", "instruit", "arbitré", "documenté",
        ],
        "ats_keywords": [
            "contrats", "contentieux", "conformité", "droit",
            "réglementation", "litiges", "juridique", "RGPD", "conseil",
        ],
        "certifications": [
            "Certification en conformité (compliance)",
            "Formation RGPD / protection des données",
            "Certification en médiation",
            "Formation rédaction d'actes",
        ],
        "section_titles": {
            "skills": "Compétences juridiques",
            "experience": "Expérience juridique",
            "education": "Formation & diplômes en droit",
        },
        "pitch": (
            "Juriste méthodique, je sécurise les engagements de l'entreprise et "
            "apporte des réponses claires, argumentées et conformes au droit."
        ),
        "value": (
            "Prévenir les risques juridiques et défendre les intérêts de "
            "l'organisation avec rigueur et éthique."
        ),
    },
    "design": {
        "label": "Design & Création",
        "keywords": [
            "designer", "graphiste", "design", "ux", "ui", "creation",
            "artistique", "direction artistique", "motion", "illustrateur",
            "maquettiste", "infographie", "branding", "photoshop", "figma",
        ],
        "titles": [
            "Designer graphique", "UI/UX Designer", "Directeur artistique",
            "Motion Designer", "Illustrateur",
        ],
        "competencies": [
            "Création d'identités visuelles et de chartes graphiques",
            "Conception d'interfaces (UI) et de parcours (UX)",
            "Réalisation de maquettes et de prototypes",
            "Mise en page print et digitale",
            "Retouche et traitement d'images",
            "Motion design et animation",
            "Recherche utilisateur et tests d'usabilité",
            "Déclinaison de supports de communication",
            "Veille design et tendances",
            "Collaboration avec les équipes produit et marketing",
        ],
        "tools": [
            "Figma", "Adobe Photoshop", "Illustrator", "InDesign",
            "After Effects", "Canva", "Sketch",
        ],
        "soft_skills": [
            "Créativité", "Sens esthétique", "Sens du détail",
            "Écoute", "Curiosité", "Gestion de projet",
        ],
        "action_verbs": [
            "conçu", "créé", "dessiné", "prototypé", "décliné",
            "illustré", "animé", "optimisé", "testé", "harmonisé",
        ],
        "ats_keywords": [
            "design", "identité visuelle", "UI", "UX", "maquettes",
            "Figma", "charte graphique", "prototypage", "création",
        ],
        "certifications": [
            "Portfolio en ligne (Behance / Dribbble)",
            "Certification UI/UX (Google / Figma)",
            "Formation motion design",
            "Certification accessibilité numérique",
        ],
        "section_titles": {
            "skills": "Compétences design & création",
            "experience": "Expérience en design",
            "education": "Formation & diplômes",
        },
        "pitch": (
            "Designer sensible et méthodique, je crée des expériences visuelles "
            "claires, esthétiques et adaptées aux besoins des utilisateurs."
        ),
        "value": (
            "Donner une identité forte et cohérente aux projets, en alliant "
            "créativité et exigence d'utilisabilité."
        ),
    },
    "agriculture": {
        "label": "Agriculture, Environnement & Agroalimentaire",
        "keywords": [
            "agronome", "agriculture", "agricole", "environnement", "elevage",
            "agroalimentaire", "durable", "foret", "peche", "horticulture",
            "sols", "irrigation", "veterinaire", "qualite alimentaire",
        ],
        "titles": [
            "Agronome", "Technicien agricole", "Responsable d'exploitation",
            "Chargé(e) d'environnement", "Vétérinaire",
        ],
        "competencies": [
            "Gestion d'exploitations agricoles",
            "Suivi des cultures et des élevages",
            "Techniques d'irrigation et de fertilisation",
            "Analyse des sols et des rendements",
            "Application des normes environnementales",
            "Gestion de la qualité agroalimentaire",
            "Planification des campagnes agricoles",
            "Encadrement des équipes de terrain",
            "Sensibilisation au développement durable",
            "Reporting et suivi des indicateurs",
        ],
        "tools": [
            "Excel", "SIG (QGIS)", "Matériel d'analyse des sols",
            "Logiciels de gestion d'exploitation", "GPS",
        ],
        "soft_skills": [
            "Rigueur", "Sens de l'observation", "Endurance",
            "Travail en équipe", "Adaptabilité", "Sens pratique",
        ],
        "action_verbs": [
            "géré", "supervisé", "analysé", "planifié", "optimisé",
            "sensibilisé", "contrôlé", "accompagné", "expérimenté", "produit",
        ],
        "ats_keywords": [
            "agriculture", "cultures", "élevage", "environnement",
            "irrigation", "qualité", "durable", "rendement", "sols",
        ],
        "certifications": [
            "Certification en agriculture durable",
            "Formation HACCP / qualité agroalimentaire",
            "Certification en gestion d'exploitation",
            "Formation SIG / cartographie",
        ],
        "section_titles": {
            "skills": "Compétences agricoles & environnementales",
            "experience": "Expérience de terrain",
            "education": "Formation & diplômes",
        },
        "pitch": (
            "Passionné(e) par le vivant, j'applique des pratiques agricoles "
            "durables et rigoureuses pour améliorer les rendements et la qualité."
        ),
        "value": (
            "Produire mieux, en respectant les sols, les ressources et les "
            "normes de qualité alimentaire."
        ),
    },
    "administratif": {
        "label": "Administration & Support",
        "keywords": [
            "secretaire", "assistant", "assistante", "administration",
            "bureautique", "accueil", "gestion administrative", "office manager",
            "back office", "standardiste", "agent administratif", "archivage",
        ],
        "titles": [
            "Assistant(e) administratif(ve)", "Secrétaire",
            "Office Manager", "Agent d'accueil", "Gestionnaire back-office",
        ],
        "competencies": [
            "Gestion administrative et documentaire",
            "Accueil physique et téléphonique",
            "Rédaction de courriers et de comptes rendus",
            "Organisation et suivi des agendas",
            "Gestion des courriers et des archives",
            "Traitement des demandes et des réclamations",
            "Saisie et mise à jour des données",
            "Coordination logistique des réunions",
            "Suivi des fournitures et des commandes",
            "Bureautique avancée",
        ],
        "tools": [
            "Microsoft Office (Word, Excel, Outlook)", "Google Workspace",
            "Logiciel de gestion documentaire", "Photocopieur / scanner",
        ],
        "soft_skills": [
            "Organisation", "Discrétion", "Sens du service", "Rigueur",
            "Communication", "Réactivité",
        ],
        "action_verbs": [
            "géré", "accueilli", "rédigé", "organisé", "suivi",
            "coordonné", "archivé", "traité", "saisi", "planifié",
        ],
        "ats_keywords": [
            "administration", "accueil", "gestion documentaire", "bureautique",
            "agenda", "archives", "courriers", "organisation", "office",
        ],
        "certifications": [
            "Formation bureautique avancée (Excel, Word)",
            "Certification secrétariat / assistanat",
            "Formation accueil et gestion des réclamations",
            "Certification en gestion documentaire",
        ],
        "section_titles": {
            "skills": "Compétences administratives",
            "experience": "Expérience administrative",
            "education": "Formation & diplômes",
        },
        "pitch": (
            "Organisé(e) et fiable, j'assure un support administratif fluide et "
            "un accueil de qualité pour faciliter le quotidien des équipes."
        ),
        "value": (
            "Faire gagner du temps aux équipes grâce à une gestion rigoureuse "
            "et un sens du service irréprochable."
        ),
    },
    "generique": {
        "label": "Profil polyvalent",
        "keywords": [],
        "titles": ["Professionnel", "Professionnelle"],
        "competencies": [
            "Gestion de projet",
            "Communication professionnelle",
            "Organisation et priorisation",
            "Travail en équipe",
            "Résolution de problèmes",
            "Adaptabilité",
            "Rigueur et fiabilité",
            "Sens du service",
        ],
        "tools": ["Microsoft Office", "Excel", "Outlook", "Google Workspace"],
        "soft_skills": [
            "Organisation", "Communication", "Esprit d'équipe",
            "Adaptabilité", "Rigueur", "Initiative",
        ],
        "action_verbs": [
            "géré", "organisé", "coordonné", "accompagné", "amélioré",
            "suivi", "développé", "planifié", "réalisé", "optimisé",
        ],
        "ats_keywords": [
            "gestion de projet", "organisation", "communication", "équipe",
            "résultats", "service", "planification",
        ],
        "certifications": [
            "Certification en gestion de projet",
            "Formation bureautique avancée",
            "Formation en communication professionnelle",
        ],
        "section_titles": {
            "skills": "Compétences clés",
            "experience": "Expérience professionnelle",
            "education": "Formation & diplômes",
        },
        "pitch": (
            "Professionnel(le) polyvalent(e), j'apporte une organisation solide "
            "et un vrai sens du résultat dans chaque mission qui m'est confiée."
        ),
        "value": (
            "Contribuer efficacement aux objectifs de l'équipe grâce à une "
            "organisation rigoureuse et une communication claire."
        ),
    },
}

DEFAULT_SECTION_ORDER = ["profil", "competences", "experiences", "formation", "langues"]

SECTION_LABELS = {
    "profil": "Profil professionnel",
    "competences": "Compétences clés",
    "experiences": "Expérience professionnelle",
    "formation": "Formation & diplômes",
    "langues": "Langues",
}


def list_job_families() -> list[dict]:
    """Retourne la liste des familles proposables dans l'interface."""
    return [
        {"id": family_id, "label": data["label"]}
        for family_id, data in JOB_FAMILIES.items()
    ]


def get_job_family(family_id: str | None) -> dict:
    """Retourne une famille par identifiant, sinon la famille générique."""
    if not family_id:
        return JOB_FAMILIES["generique"]
    return JOB_FAMILIES.get(family_id.strip().lower(), JOB_FAMILIES["generique"])


def family_id_for(family: dict) -> str:
    for family_id, data in JOB_FAMILIES.items():
        if data is family:
            return family_id
    return "generique"


def detect_job_family(*texts: str) -> dict:
    """Détecte la famille la plus probable à partir d'un ou plusieurs textes.

    Le score combine les mots-clés de la famille et les intitulés de poste.
    La famille générique sert de repli si aucun indice n'est trouvé.
    """
    corpus = " ".join(t for t in texts if t)
    normalized = normalize_token(corpus)
    if not normalized:
        return JOB_FAMILIES["generique"]

    best_family = JOB_FAMILIES["generique"]
    best_score = 0

    for family_id, data in JOB_FAMILIES.items():
        if family_id == "generique":
            continue
        score = 0
        for keyword in data["keywords"]:
            token = normalize_token(keyword)
            if token and token in normalized:
                # Les expressions longues sont plus discriminantes.
                score += 2 if " " in token else 1
        for title in data.get("titles", []):
            token = normalize_token(title)
            if token and token in normalized:
                score += 2
        if score > best_score:
            best_score = score
            best_family = data

    return best_family if best_score > 0 else JOB_FAMILIES["generique"]
