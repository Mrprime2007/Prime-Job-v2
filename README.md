# Prime Job

Plateforme web intelligente dédiée à l'**emploi**, aux **stages** et aux **services professionnels**, adaptée au marché camerounais et africain.

## Architecture technique

- **Backend** : Python 3.12 + Django 5 + Django REST Framework + SimpleJWT + drf-spectacular (OpenAPI/Swagger)
- **Asynchrone & Notifications** : Celery + Redis
- **Base de données** : PostgreSQL 16 (avec fallback SQLite pour tests rapides locaux sans Docker)
- **Frontend** : Next.js 15 (App Router) + React + TypeScript + CSS moderne (Design System dédié)
- **Conteneurisation** : Docker & Docker Compose
- **Moteur IA (`ai_engine`)** : Architecture hybride (moteur déterministe explicable prêt à l'emploi + adaptateur optionnel LLM OpenAI/Gemini via variable d'environnement)
  - `PrimeMatch` : Scoring de compatibilité (70 % compétences, 20 % expérience, 10 % localisation)
  - `PrimeCV` : Structuration, reformulation et adaptation de CV
  - `PrimeCareer` : Analyse des écarts de compétences et pistes d'orientation
  - `PrimeInterview` : Génération de questions ciblées et évaluation structurée
  - `PrimeSearch` : Compréhension de requêtes en langage naturel (FR/EN)

## Améliorations apportées par rapport au cahier des charges initial

1. **Documentation API interactive** via OpenAPI 3 (`/api/docs/` et `/api/redoc/`).
2. **Workflow complet de demandes de prestations** (`ServiceRequest`) avec suivi d'état entre clients et prestataires.
3. **Historique d'audit des candidatures** (`ApplicationStatusHistory`) et système de favoris (`SavedOpportunity`).
4. **Badge de vérification** (`is_verified`) pour entreprises et prestataires + module de signalement (`Report`) pour lutter contre les fausses annonces.
5. **Adaptation marché camerounais & africain** : devise `XAF (FCFA)` par défaut, référentiel de villes locales (Yaoundé, Douala, Buea, Bafoussam, Garoua, Kribi, etc.), contact WhatsApp optionnel pour prestataires.
6. **Moteur IA hybride** : fonctionne immédiatement hors-ligne grâce au parsing/scoring sémantique local, et bascule vers un LLM si `AI_PROVIDER_API_KEY` est défini.
7. **Jeu de données de démonstration** (`python manage.py seed_primejob`) et suite de tests automatisés.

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

## Feuille de route

Voir [ROADMAP.md](ROADMAP.md) pour les prochaines étapes : emails réels, déploiement, conformité, paiement Mobile Money, temps réel et croissance.

