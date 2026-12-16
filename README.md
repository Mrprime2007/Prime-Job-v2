# Prime Job

Plateforme web intelligente dédiée à l'**emploi**, aux **stages** et aux **services professionnels**, adaptée au marché camerounais et africain.

## Architecture technique

- **Backend** : Python 3.12 + Django 5 + Django REST Framework + SimpleJWT + drf-spectacular (OpenAPI/Swagger)
- **Asynchrone & Notifications** : Celery + Redis
- **Base de données** : PostgreSQL 16 (avec fallback SQLite pour tests rapides locaux sans Docker)
- **Frontend** : Next.js 15 (App Router) + React + TypeScript + CSS moderne (Design System dédié)
- **Conteneurisation** : Docker & Docker Compose
- **Moteur IA (`ai_engine`)** : Architecture hybride (moteur déterministe explicable prêt à l'emploi + adaptateur optionnel LLM OpenAI/Gemini via variable d'environnement)
  - `PrimeMatch` : scoring de compatibilité explicable (compétences 70 %, expérience 20 %, localisation 10 %), avec compétences essentielles pondérées, compétences proches/transférables, preuve pour chaque point attribué, plan d'action, complétude de profil et axes d'entretien
  - `PrimeCV` : 6 types de CV (anti-chronologique, chronologique, par compétences, mixte, débutant, vidéo) × 7 modèles visuels, adaptation au métier et recommandation automatique
  - `PrimeCareer` : analyse des écarts de compétences et pistes d'orientation
  - `PrimeInterview` : entretien structuré (questions comportementales STAR + techniques par métier) et grille d'évaluation détaillée (clarté, structure, impact, pertinence, appropriation)
  - `PrimeSearch` : compréhension de requêtes en langage naturel (FR/EN), expressions entre guillemets, exclusions (`-mot`, `NOT`, `sauf`), salaire minimum (`300k`, `250 000 FCFA`), classement par pertinence et élargissement transparent des critères
  - `PrimeAssistant` : assistant conversationnel local couvrant emploi, CV, entretiens, développement personnel, marketing, management, contrats (CDI/CDD) et LinkedIn (socle de connaissances de 29 thèmes)

## Améliorations apportées par rapport au cahier des charges initial

1. **Documentation API interactive** via OpenAPI 3 (`/api/docs/` et `/api/redoc/`), activée uniquement quand `DJANGO_DEBUG=True`.
2. **Workflow complet de demandes de prestations** (`ServiceRequest`) avec suivi d'état entre clients et prestataires.
3. **Historique d'audit des candidatures** (`ApplicationStatusHistory`) et système de favoris (`SavedOpportunity`).
4. **Badge de vérification** (`is_verified`) pour entreprises et prestataires + module de signalement (`Report`) pour lutter contre les fausses annonces.
5. **Adaptation marché camerounais & africain** : devise `XAF (FCFA)` par défaut, référentiel de villes locales (Yaoundé, Douala, Buea, Bafoussam, Garoua, Kribi, etc.), contact WhatsApp optionnel pour prestataires.
6. **Moteur IA hybride** : fonctionne immédiatement hors-ligne grâce au parsing/scoring sémantique local, et bascule vers un LLM si `AI_PROVIDER_API_KEY` est défini.
7. **Jeu de données de démonstration** (`python manage.py seed_primejob`) et suite de tests automatisés.
8. **Identité visuelle et animations** : logo « mallette » dégradé indigo → cyan → émeraude (SVG + PNG 512/192/180), écran d'ouverture « Bienvenue sur Prime Job » (aussi sur mobile), célébration d'inscription (logo qui s'ouvre en 3D, confettis, message personnalisé selon le rôle) et effets saisonniers d'hiver discrets.
9. **Navigation professionnelle** : barre avec pastilles actives, badges de messages/notifications, avatar et rôle, panneau mobile animé, élévation au défilement.
10. **Remise à zéro sécurisée** : `python manage.py reset_primejob` vide les données et les comptes tout en conservant l'administrateur et le référentiel de compétences (`--dry-run` disponible).

## Déploiement actuel

- Frontend : https://prime-job-frontend.vercel.app
- API : https://prime-job-backend.vercel.app/api/v1/health/
- Documentation : désactivée en production (`DJANGO_DEBUG=False`)
- Base : PostgreSQL Neon (`fra1`), fichiers média stockés en base

## Démarrage rapide avec Docker

```bash
cp .env.example .env
docker compose up --build
```

- Frontend : http://localhost:3000
- Backend API : http://localhost:8000/api/v1/
- Documentation Swagger : http://localhost:8000/api/docs/

## Démarrage manuel (sans Docker)

### Backend
```bash
cd backend
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python manage.py makemigrations
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

## Vérification email à l'inscription

L'inscription ne crée plus de compte actif immédiatement : un code OTP à 6 chiffres est envoyé à l'adresse indiquée, puis saisi dans l'application. Cela prouve que l'adresse existe réellement (boîte Gmail, Outlook, entreprise, etc.) sans dépendre d'une API Google non publique.

Variables à définir sur le backend (Vercel) pour utiliser Gmail en SMTP :

```env
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=votre-boite@gmail.com
EMAIL_HOST_PASSWORD=mot-de-passe-application-gmail
DEFAULT_FROM_EMAIL=votre-boite@gmail.com
EMAIL_VERIFICATION_TTL_MINUTES=10
```

Le `EMAIL_HOST_PASSWORD` doit être un **mot de passe d'application** Gmail (pas le mot de passe du compte). Sans ces variables, l'inscription refuse d'envoyer le code en production au lieu de laisser un compte inactif sans vérification.

## Feuille de route

Voir [ROADMAP.md](ROADMAP.md) pour les prochaines étapes : emails réels, déploiement, conformité, paiement Mobile Money, temps réel et croissance.

