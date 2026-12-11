# Feuille de route Prime Job — de 85 % à 100 %

> État vérifié au dernier commit : **18 tests backend OK**, `tsc` OK, build production OK (13 pages), messagerie + PrimeSearch + CV/lettres + ambiance saisonnière livrés.

## Légende

- **P0** : bloquant pour une mise en production publique.
- **P1** : important pour la qualité, la confiance et la rétention.
- **P2** : confort, croissance, optimisation.
- Effort en **jours-homme (jh)** pour un développeur à temps plein, hors contenu métier et partenariats.

## Phase 0 — Finitions immédiates (2–3 jh)

| # | Tâche | Prio | Effort | Détail / critère d'acceptation |
|---|---|---|---|---|
| 0.1 | Notifications cliquables | P1 | 0,5 jh | Les cartes de notification ouvrent leur lien (`/messages`, `/opportunites/...`) et marquent comme lu. |
| 0.2 | États vides / erreurs messagerie | P1 | 0,5 jh | Bouton « Réessayer », message clair si l'API tombe, pas de spinner infini. |
| 0.3 | Vérification mobile | P0 | 0,5 jh | Chat, onglets, recherche et formulaires testés à 360 px et 414 px. |
| 0.4 | Nettoyage libellés | P1 | 0,5 jh | Fin des mentions « V2 » dans la documentation et les écrans ; README aligné sur « Prime Job ». |
| 0.5 | Journal d'erreurs front | P1 | 0,5 jh | Gestion centralisée des erreurs `apiFetch` + messages utilisateur cohérents. |

## Phase 1 — Socle production (10–14 jh)

| # | Tâche | Prio | Effort | Détail / critère d'acceptation |
|---|---|---|---|---|
| 1.1 | Emails transactionnels réels | P0 | 2 jh | Fournisseur SMTP (Brevo/SendGrid/Mailgun), templates HTML : vérification, réinitialisation, candidature reçue, statut, nouveau message. Hook des tâches Celery existantes. Test d'envoi réel en staging. |
| 1.2 | Infra & déploiement | P0 | 3–4 jh | PostgreSQL managé, Redis, backend + frontend déployés (render.yaml ou VPS), domaine + HTTPS, variables d'environnement, CORS/CSRF/hosts, migrations automatiques. |
| 1.3 | Stockage médias | P0 | 1–2 jh | S3 / Cloudflare R2 pour CV, pièces jointes, logos ; URLs signées ou publiques selon le type ; nettoyage des fichiers orphelins. |
| 1.4 | Sauvegardes & restauration | P0 | 1 jh | Backup quotidien PostgreSQL + médias, rétention 30 jours, procédure de restauration testée. |
| 1.5 | Durcissement sécurité | P0 | 2 jh | Revoir throttling (auth, IA, upload), validation stricte des fichiers, en-têtes de sécurité, cookies, politique de mots de passe, protection contre l'énumération des comptes. |
| 1.6 | CI/CD | P1 | 2 jh | GitHub Actions : `pytest`, `makemigrations --check`, `tsc`, `next build` ; déploiement automatique sur staging puis production après validation. |
| 1.7 | Monitoring & alertes | P1 | 1 jh | Sentry (back + front), healthcheck `/api/health`, alerte email/Slack sur erreur 5xx et échec de tâche Celery. |

**Jalon A — Bêta privée : fin de la Phase 1 (≈ 2 semaines).**

## Phase 2 — Qualité, accessibilité, conformité (7–9 jh)

| # | Tâche | Prio | Effort | Détail / critère d'acceptation |
|---|---|---|---|---|
| 2.1 | Tests e2e Playwright | P1 | 3–4 jh | Parcours : inscription/connexion, recherche PrimeSearch, candidature avec pièces jointes, messagerie candidat ↔ recruteur, publication d'offre. Exécutés en CI. |
| 2.2 | Accessibilité & responsive | P1 | 2 jh | Audit Lighthouse/axe, navigation clavier, focus visibles, contrastes, labels ARIA, `prefers-reduced-motion` (déjà en place à vérifier). |
| 2.3 | Juridique & RGPD | P0 | 2–3 jh | CGU, politique de confidentialité, mentions légales, bandeau cookies si analytics, export et suppression de compte, durées de conservation. |
| 2.4 | Qualité des données | P2 | 1 jh | Commandes de contrôle : offres expirées, comptes inactifs, médias manquants, doublons de compétences. |

**Jalon B — Bêta publique : fin de la Phase 2 (≈ 3–4 semaines).**

## Phase 3 — Monétisation (8–12 jh)

| # | Tâche | Prio | Effort | Détail / critère d'acceptation |
|---|---|---|---|---|
| 3.1 | Modèle économique | P0 | 1 jh | Choix : abonnement recruteur, boost d'offre, commission prestataire ou gratuité + options. Documenté et validé. |
| 3.2 | Paiement Mobile Money | P0 | 3–4 jh | MTN MoMo / Orange Money (Cameroun), initiation, callback/webhook, statut, remboursement, idempotence. |
| 3.3 | Paiement carte (international) | P1 | 2–3 jh | Stripe Checkout ou équivalent, webhooks, factures PDF. |
| 3.4 | Abonnements, quotas, boosts | P0 | 2–3 jh | Plans, limites (offres actives, contacts), mise en avant d'offres, expiration automatique. |
| 3.5 | Back-office revenus | P1 | 1–2 jh | Liste des transactions, statuts, export CSV, remboursements. |

**Jalon C — Lancement commercial : fin de la Phase 3 (≈ 5–7 semaines).**

## Phase 4 — Temps réel & rétention (4–6 jh)

| # | Tâche | Prio | Effort | Détail / critère d'acceptation |
|---|---|---|---|---|
| 4.1 | Chat temps réel | P1 | 2–3 jh | Django Channels + Redis (ou SSE) pour supprimer le polling 6–15 s ; indicateur de saisie et accusés de lecture. |
| 4.2 | Notifications push PWA | P1 | 1–2 jh | Abonnement navigateur, push sur nouveau message et changement de statut de candidature. |
| 4.3 | Relances & digests | P2 | 1 jh | Tâches Celery : offres correspondantes hebdomadaires, candidatures sans réponse, messages non lus. |
| 4.4 | Signalement / blocage chat | P1 | 1 jh | Bouton de signalement dans le fil, blocage d'un contact, lien avec le module `moderation`. |

## Phase 5 — Croissance (continu)

| # | Tâche | Prio | Effort | Détail |
|---|---|---|---|---|
| 5.1 | SEO & partage | P2 | 1–2 jh | Metadata par offre, Open Graph, sitemap, robots, données structurées `JobPosting`. |
| 5.2 | Analytics produit | P2 | 1 jh | Plausible ou GA4 : inscription, recherche, candidature, premier message, taux de conversion. |
| 5.3 | Modération renforcée | P1 | 2 jh | File de signalements, sanctions, historique d'audit, vérification d'entreprise. |
| 5.4 | Contenu & partenariats | P2 | variable | Vraies offres, entreprises vérifiées, prestataires, campagnes de lancement. |

## Chemin critique & jalons

| Jalon | Contenu | Durée estimée |
|---|---|---|
| **A — Bêta privée** | Phases 0 + 1 (emails, déploiement, sécurité, backups, CI) | ~ 2 semaines |
| **B — Bêta publique** | + Phase 2 (e2e, accessibilité, RGPD, monitoring) | ~ 3–4 semaines |
| **C — Lancement commercial** | + Phase 3 (paiement Mobile Money, abonnements) | ~ 5–7 semaines |
| **D — Produit mature** | + Phases 4 et 5 (temps réel, push, SEO, analytics) | ~ 7–9 semaines |

**Total : 32–44 jh** hors contenu réel et partenariats, soit **6 à 9 semaines** pour un développeur seul, **3 à 5 semaines** à deux.

## Prochaines 3 actions concrètes

1. **Choisir l'infrastructure** : hébergeur (Render/VPS), fournisseur email, stockage médias (S3/R2).
2. **Brancher les emails transactionnels** et les tester en staging (vérification, candidature, message).
3. **Mettre en place la CI** (pytest + tsc + build) avant le premier déploiement public.

## Ce qui est déjà solide

- Architecture Django/Next.js, rôles et parcours métier complets.
- PrimeMatch, PrimeCV, PrimeLettre, PrimeCareer, PrimeInterview, PrimeSearch.
- Messagerie candidats/recruteurs/prestataires avec pièces jointes et liens WhatsApp.
- Branding Prime Job, logo, PWA, ambiance saisonnière, thème clair/sombre.
- 18 tests backend, build production, documentation OpenAPI.
