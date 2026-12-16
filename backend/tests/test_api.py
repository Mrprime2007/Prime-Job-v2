import re

import pytest
from django.contrib.auth import get_user_model
from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from rest_framework import status
from rest_framework.test import APIClient

from accounts.models import CandidateProfile, CompanyProfile, ProviderProfile, Skill, UserRole
from opportunities.models import Opportunity
from services.models import ServiceOffering

User = get_user_model()


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def demo_actors(db):
    py = Skill.objects.create(name="Python", category="Backend")
    dj = Skill.objects.create(name="Django", category="Backend")
    react = Skill.objects.create(name="React", category="Frontend")

    cand_user = User.objects.create_user(
        email="cand@test.cm",
        password="StrongPassword123!",
        first_name="Amina",
        last_name="Test",
        role=UserRole.CANDIDAT,
        city="Yaoundé",
    )
    cand_profile = CandidateProfile.objects.create(
        user=cand_user,
        headline="Développeuse Python/Django",
        years_of_experience=2,
        desired_locations=["Yaoundé"],
    )
    cand_profile.skills.set([py, dj])

    rec_user = User.objects.create_user(
        email="rec@test.cm",
        password="StrongPassword123!",
        first_name="Paul",
        last_name="Recruteur",
        role=UserRole.RECRUTEUR,
        city="Yaoundé",
    )
    company = CompanyProfile.objects.create(
        owner=rec_user, name="CamTech", city="Yaoundé", is_verified=True
    )

    prov_user = User.objects.create_user(
        email="prov@test.cm",
        password="StrongPassword123!",
        first_name="Brice",
        last_name="Prestataire",
        role=UserRole.PRESTATAIRE,
        city="Douala",
    )
    provider = ProviderProfile.objects.create(
        user=prov_user, business_name="Brice Studio", city="Douala"
    )

    admin_user = User.objects.create_superuser(
        email="admin@test.cm",
        password="StrongPassword123!",
        first_name="Admin",
        last_name="Root",
    )

    job = Opportunity.objects.create(
        opportunity_type=Opportunity.OpportunityType.EMPLOI,
        company=company,
        created_by=rec_user,
        title="Développeur Backend Python",
        domain="Informatique",
        description="Conception API Django REST et PostgreSQL.",
        experience_level=Opportunity.ExperienceLevel.JUNIOR,
        min_experience_years=1,
        location_city="Yaoundé",
        contract_type=Opportunity.ContractType.CDI,
    )
    job.required_skills.set([py, dj, react])

    stage = Opportunity.objects.create(
        opportunity_type=Opportunity.OpportunityType.STAGE,
        company=company,
        created_by=rec_user,
        title="Stage en informatique",
        domain="Informatique",
        description="Stage académique développement web à Yaoundé pour étudiant débutant.",
        experience_level=Opportunity.ExperienceLevel.SANS_EXPERIENCE,
        min_experience_years=0,
        location_city="Yaoundé",
        internship_type=Opportunity.InternshipType.ACADEMIQUE,
        duration_months=4,
    )
    stage.required_skills.set([py])

    service = ServiceOffering.objects.create(
        provider=provider,
        title="Création site vitrine Next.js",
        domain="Développement Web",
        description="Site professionnel rapide et responsive.",
        price_xaf=150000,
        city="Douala",
    )

    return {
        "candidate": cand_user,
        "recruiter": rec_user,
        "provider": prov_user,
        "admin": admin_user,
        "company": company,
        "job": job,
        "stage": stage,
        "service": service,
    }


@pytest.mark.django_db
@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
def test_register_and_login_flow(api_client):
    email = "nouveau@primejob.cm"
    res = api_client.post(
        "/api/v1/auth/register/",
        {
            "email": email,
            "password": "Password2026!",
            "first_name": "Koffi",
            "last_name": "Mensah",
            "role": "CANDIDAT",
            "city": "Yaoundé",
        },
        format="json",
    )
    assert res.status_code == status.HTTP_201_CREATED
    assert res.data["requires_verification"] is True
    assert "access" not in res.data

    assert len(mail.outbox) == 1
    match = re.search(r"\b\d{6}\b", mail.outbox[0].body)
    assert match is not None

    confirm = api_client.post(
        "/api/v1/auth/email-verification/confirm/",
        {"email": email, "code": match.group(0)},
        format="json",
    )
    assert confirm.status_code == status.HTTP_200_OK
    assert "access" in confirm.data
    assert confirm.data["user"]["role"] == "CANDIDAT"

    login = api_client.post(
        "/api/v1/auth/login/",
        {"email": email, "password": "Password2026!"},
        format="json",
    )
    assert login.status_code == status.HTTP_200_OK
    assert login.data["user"]["is_email_verified"] is True


@pytest.mark.django_db
def test_application_lifecycle_and_notifications(api_client, demo_actors):
    api_client.force_authenticate(user=demo_actors["candidate"])
    apply_res = api_client.post(
        "/api/v1/applications/",
        {
            "opportunity_id": demo_actors["job"].id,
            "cover_letter": "Très motivée pour rejoindre CamTech.",
        },
        format="json",
    )
    assert apply_res.status_code == status.HTTP_201_CREATED
    assert apply_res.data["match_score"] > 0
    app_id = apply_res.data["id"]

    # Doublon interdit
    dup_res = api_client.post(
        "/api/v1/applications/",
        {"opportunity_id": demo_actors["job"].id},
        format="json",
    )
    assert dup_res.status_code == status.HTTP_400_BAD_REQUEST

    # Le recruteur fait évoluer le statut
    api_client.force_authenticate(user=demo_actors["recruiter"])
    status_res = api_client.patch(
        f"/api/v1/applications/{app_id}/update_status/",
        {"status": "preselectionnee", "comment": "Entretien planifié"},
        format="json",
    )
    assert status_res.status_code == status.HTTP_200_OK
    assert status_res.data["status"] == "preselectionnee"
    assert len(status_res.data["status_history"]) == 2


@pytest.mark.django_db
def test_services_and_request_workflow(api_client, demo_actors):
    res = api_client.post(
        "/api/v1/services/requests/",
        {
            "service": demo_actors["service"].id,
            "requester_name": "Client Entreprise",
            "requester_email": "client@pme.cm",
            "message": "Besoin d'un site web sous 2 semaines.",
            "budget_xaf": 200000,
        },
        format="json",
    )
    assert res.status_code == status.HTTP_201_CREATED
    req_id = res.data["id"]

    api_client.force_authenticate(user=demo_actors["provider"])
    upd = api_client.patch(
        f"/api/v1/services/requests/{req_id}/update_status/",
        {"status": "acceptee", "provider_reply": "Disponible dès lundi."},
        format="json",
    )
    assert upd.status_code == status.HTTP_200_OK
    assert upd.data["status"] == "acceptee"


@pytest.mark.django_db
def test_ai_modules_end_to_end(api_client, demo_actors):
    # 1. PrimeSearch en langage naturel (public)
    search_res = api_client.post(
        "/api/v1/ai/primesearch/",
        {
            "query": "Je cherche un stage en informatique à Yaoundé, accessible à un étudiant sans expérience."
        },
        format="json",
    )
    assert search_res.status_code == status.HTTP_200_OK
    assert search_res.data["extracted_criteria"]["opportunity_type"] == "STAGE"
    assert search_res.data["extracted_criteria"]["location"] == "Yaoundé"
    assert search_res.data["extracted_criteria"]["experience_level"] == "sans_experience"
    assert search_res.data["count"] >= 1

    # 2. PrimeMatch
    api_client.force_authenticate(user=demo_actors["candidate"])
    match_res = api_client.get(f"/api/v1/ai/primematch/{demo_actors['job'].slug}/")
    assert match_res.status_code == status.HTTP_200_OK
    assert 0 <= match_res.data["total_score"] <= 100
    assert "Python" in match_res.data["matched_skills"]
    assert "React" in match_res.data["missing_skills"]

    # 3. PrimeCV
    cv_res = api_client.post(
        "/api/v1/ai/primecv/",
        {
            "raw_text": "J'ai fait une API en Python et Django.",
            "opportunity_slug": demo_actors["job"].slug,
        },
        format="json",
    )
    assert cv_res.status_code == status.HTTP_200_OK
    assert cv_res.data["completeness_score"] >= 30

    # 4. PrimeCareer
    career_res = api_client.post(
        "/api/v1/ai/primecareer/", {"goal": "Full-Stack"}, format="json"
    )
    assert career_res.status_code == status.HTTP_200_OK
    assert len(career_res.data["recommended_tracks"]) >= 1

    # 5. PrimeInterview
    q_res = api_client.post(
        "/api/v1/ai/primeinterview/questions/",
        {"opportunity_slug": demo_actors["job"].slug},
        format="json",
    )
    assert q_res.status_code == status.HTTP_200_OK
    assert len(q_res.data["questions"]) >= 3

    eval_res = api_client.post(
        "/api/v1/ai/primeinterview/evaluate/",
        {
            "question": q_res.data["questions"][0]["question"],
            "answer": "Dans mon contexte précédent, l'objectif était de livrer une API pour 5000 utilisateurs. D'abord j'ai modélisé PostgreSQL, ensuite développé avec Django, avec un résultat mesuré de 40% de gain de temps.",
        },
        format="json",
    )
    assert eval_res.status_code == status.HTTP_200_OK
    assert eval_res.data["overall_score"] >= 60


@pytest.mark.django_db
def test_admin_stats_rbac(api_client, demo_actors):
    api_client.force_authenticate(user=demo_actors["candidate"])
    forbidden = api_client.get("/api/v1/moderation/stats/")
    assert forbidden.status_code == status.HTTP_403_FORBIDDEN

    api_client.force_authenticate(user=demo_actors["admin"])
    ok = api_client.get("/api/v1/moderation/stats/")
    assert ok.status_code == status.HTTP_200_OK
    assert ok.data["opportunities_published"] == 2


@pytest.mark.django_db
def test_primeassistant_role_advice_and_geolocation(api_client, demo_actors):
    # Visiteur
    vis = api_client.post("/api/v1/ai/assistant/", {"question": "Par où commencer ?"}, format="json")
    assert vis.status_code == status.HTTP_200_OK
    assert vis.data["role"] == "VISITEUR"
    assert len(vis.data["tips"]) >= 1

    # Candidat
    api_client.force_authenticate(user=demo_actors["candidate"])
    cand = api_client.post("/api/v1/ai/assistant/", {"question": "Quel métier ?"}, format="json")
    assert cand.status_code == status.HTTP_200_OK
    assert cand.data["role"] == "CANDIDAT"
    assert "orientation" in cand.data

    # Recruteur
    api_client.force_authenticate(user=demo_actors["recruiter"])
    rec = api_client.post("/api/v1/ai/assistant/", {}, format="json")
    assert rec.status_code == status.HTTP_200_OK
    assert rec.data["role"] == "RECRUTEUR"

    # Géolocalisation (ville connue)
    geo = api_client.get("/api/v1/ai/geocode/?q=Yaound%C3%A9")
    assert geo.status_code == status.HTTP_200_OK
    assert geo.data["city"] == "Yaoundé"

    rev = api_client.get("/api/v1/ai/reverse-geocode/?lat=3.8480&lon=11.5021")
    assert rev.status_code == status.HTTP_200_OK
    assert "city" in rev.data
    assert len(rev.data["nearest_hubs"]) >= 1


@pytest.mark.django_db
def test_primeassistant_answers_free_knowledge_questions(api_client, demo_actors):
    """L'assistant répond aux questions libres (LinkedIn, motivation, contrats, marketing, conflit)."""
    api_client.force_authenticate(user=demo_actors["candidate"])

    linkedin = api_client.post(
        "/api/v1/ai/assistant/", {"question": "Connais-tu LinkedIn ?"}, format="json"
    )
    assert linkedin.status_code == status.HTTP_200_OK
    assert "LinkedIn" in linkedin.data["answer"]

    motivation = api_client.post(
        "/api/v1/ai/assistant/",
        {"question": "Conseils pour rester motivé dans ma recherche"},
        format="json",
    )
    assert motivation.status_code == status.HTTP_200_OK
    motivation_text = " ".join(
        [motivation.data["answer"], *(motivation.data.get("tips") or [])]
    ).lower()
    assert any(
        word in motivation_text
        for word in ("motiv", "élan", "objectif", "rythme", "régularité", "progression")
    )

    contrats = api_client.post(
        "/api/v1/ai/assistant/", {"question": "Quelle différence entre CDD et CDI ?"}, format="json"
    )
    assert contrats.status_code == status.HTTP_200_OK
    assert "CDI" in contrats.data["answer"]

    conflit = api_client.post(
        "/api/v1/ai/assistant/", {"question": "Comment gérer un conflit dans mon équipe ?"}, format="json"
    )
    assert conflit.status_code == status.HTTP_200_OK
    assert "problème" in conflit.data["answer"].lower()

    marketing = api_client.post(
        "/api/v1/ai/assistant/", {"question": "C'est quoi la méthode AIDA ?"}, format="json"
    )
    assert marketing.status_code == status.HTTP_200_OK
    assert "AIDA" in marketing.data["answer"]


@pytest.mark.django_db
def test_candidate_can_toggle_saved_opportunity(api_client, demo_actors):
    """Régression : un candidat doit pouvoir sauvegarder une offre publiée qu'il n'a pas créée."""
    api_client.force_authenticate(user=demo_actors["candidate"])
    job = demo_actors["job"]

    save_res = api_client.post(f"/api/v1/opportunities/{job.slug}/toggle_save/")
    assert save_res.status_code == status.HTTP_201_CREATED
    assert save_res.data["saved"] is True

    list_res = api_client.get("/api/v1/opportunities/")
    saved_items = [o for o in list_res.data["results"] if o["slug"] == job.slug]
    assert saved_items and saved_items[0]["is_saved"] is True

    unsave_res = api_client.post(f"/api/v1/opportunities/{job.slug}/toggle_save/")
    assert unsave_res.status_code == status.HTTP_200_OK
    assert unsave_res.data["saved"] is False


@pytest.mark.django_db
def test_admin_can_update_application_status(api_client, demo_actors):
    """Régression : un administrateur doit pouvoir modérer le statut d'une candidature."""
    api_client.force_authenticate(user=demo_actors["candidate"])
    apply_res = api_client.post(
        "/api/v1/applications/",
        {"opportunity_id": demo_actors["job"].id, "cover_letter": "Candidature à modérer."},
        format="json",
    )
    assert apply_res.status_code == status.HTTP_201_CREATED
    app_id = apply_res.data["id"]

    api_client.force_authenticate(user=demo_actors["admin"])
    update_res = api_client.patch(
        f"/api/v1/applications/{app_id}/update_status/",
        {"status": "preselectionnee", "comment": "Vérifié par l'administration."},
        format="json",
    )
    assert update_res.status_code == status.HTTP_200_OK
    assert update_res.data["status"] == "preselectionnee"

    api_client.force_authenticate(user=demo_actors["provider"])
    forbidden = api_client.patch(
        f"/api/v1/applications/{app_id}/update_status/",
        {"status": "retenue"},
        format="json",
    )
    assert forbidden.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.django_db
def test_job_families_endpoint_is_public(api_client):
    res = api_client.get("/api/v1/ai/job-families/")
    assert res.status_code == status.HTTP_200_OK
    ids = {family["id"] for family in res.data["families"]}
    assert {"enseignement", "informatique", "sante", "generique"} <= ids
    assert res.data["default"] == "generique"


@pytest.mark.django_db
def test_primecv_tailors_document_to_profession(api_client, demo_actors):
    """Un CV d'enseignant ne doit pas ressembler à un CV de développeur."""
    api_client.force_authenticate(user=demo_actors["candidate"])

    teacher = api_client.post(
        "/api/v1/ai/primecv/",
        {
            "raw_text": "J'ai préparé des cours de mathématiques et évalué les élèves.",
            "headline": "Enseignante de mathématiques",
            "experiences": [
                {
                    "title": "Professeure de mathématiques",
                    "company": "Lycée de Yaoundé",
                    "description": "J'ai fait des cours et participé aux conseils de classe.",
                }
            ],
            "skills": ["Pédagogie", "Gestion de classe"],
            "target_role": "Enseignant de mathématiques",
            "sector": "Éducation",
            "education": [
                {"degree": "Licence en mathématiques", "school": "Université de Yaoundé I", "year": "2022"}
            ],
            "languages": ["Français", "Anglais"],
        },
        format="json",
    )
    assert teacher.status_code == status.HTTP_200_OK
    data = teacher.data
    assert data["job_family"]["id"] == "enseignement"
    assert data["cv_document"]["job_family"]["id"] == "enseignement"
    titles = [section["title"] for section in data["cv_document"]["sections"]]
    assert "Compétences pédagogiques" in titles
    # Les rubriques historiques restent présentes pour compatibilité.
    for key in (
        "completeness_score",
        "improved_headline",
        "extracted_skills",
        "rewritten_experiences",
        "tailoring_tips",
        "recommendations",
    ):
        assert key in data

    developer = api_client.post(
        "/api/v1/ai/primecv/",
        {
            "raw_text": "Développement d'API Django et React.",
            "headline": "Développeuse full-stack",
            "skills": ["Python", "Django", "React"],
            "target_role": "Développeur Full-Stack",
            "sector": "Informatique",
        },
        format="json",
    )
    assert developer.status_code == status.HTTP_200_OK
    assert developer.data["job_family"]["id"] == "informatique"
    dev_titles = [section["title"] for section in developer.data["cv_document"]["sections"]]
    assert "Compétences pédagogiques" not in dev_titles


@pytest.mark.django_db
def test_primecoverletter_generates_standard_structure(api_client, demo_actors):
    api_client.force_authenticate(user=demo_actors["candidate"])

    res = api_client.post(
        "/api/v1/ai/primecoverletter/",
        {
            "target_role": "Enseignant de mathématiques",
            "company_name": "Complexe Scolaire Bilingue",
            "company_sector": "Éducation",
            "company_city": "Yaoundé",
            "company_description": "Établissement bilingue accueillant 800 élèves.",
            "job_family": "enseignement",
        },
        format="json",
    )
    assert res.status_code == status.HTTP_200_OK
    data = res.data
    assert data["job_family"]["id"] == "enseignement"
    assert data["subject"].startswith("Candidature au poste")
    labels = [block["label"] for block in data["structure"]]
    for label in ("Expéditeur", "Destinataire", "Objet", "Corps de la lettre", "Signature"):
        assert label in labels
    assert data["greeting"] == "Madame, Monsieur,"
    assert "salutations distinguées" in data["formula"]
    assert 120 <= data["word_count"] <= 400
    assert "Amina" in data["full_text"]

    english = api_client.post(
        "/api/v1/ai/primecoverletter/",
        {
            "target_role": "Math Teacher",
            "company_name": "Bilingual School",
            "language": "en",
        },
        format="json",
    )
    assert english.status_code == status.HTTP_200_OK
    assert english.data["language"] == "en"
    assert english.data["subject"].startswith("Application for the position")
    assert "Dear Hiring Manager" in english.data["greeting"]
    assert "Yours sincerely" in english.data["formula"]


@pytest.mark.django_db
def test_primecv_accepts_empty_payload(api_client, demo_actors):
    """Le générateur ne doit jamais planter sur un profil incomplet."""
    api_client.force_authenticate(user=demo_actors["candidate"])
    res = api_client.post("/api/v1/ai/primecv/", {}, format="json")
    assert res.status_code == status.HTTP_200_OK
    assert res.data["cv_document"]["sections"][0]["type"] == "profil"

    letter = api_client.post("/api/v1/ai/primecoverletter/", {}, format="json")
    assert letter.status_code == status.HTTP_200_OK
    assert letter.data["warnings"]


@pytest.mark.django_db
def test_candidate_and_recruiter_can_chat(api_client, demo_actors):
    candidate = demo_actors["candidate"]
    recruiter = demo_actors["recruiter"]

    # Le candidat ouvre la conversation depuis une offre.
    api_client.force_authenticate(user=candidate)
    start = api_client.post(
        "/api/v1/messaging/conversations/",
        {
            "participant_id": recruiter.id,
            "opportunity_id": demo_actors["job"].id,
            "message": "Bonjour, je souhaite échanger au sujet du poste.",
        },
        format="json",
    )
    assert start.status_code == status.HTTP_201_CREATED
    conversation_id = start.data["id"]
    assert start.data["other_participant"]["id"] == recruiter.id
    assert start.data["last_message"]["body"].startswith("Bonjour")

    # Deuxième ouverture : même fil, pas de doublon.
    again = api_client.post(
        "/api/v1/messaging/conversations/",
        {"participant_id": recruiter.id},
        format="json",
    )
    assert again.status_code == status.HTTP_200_OK
    assert again.data["id"] == conversation_id

    # Le recruteur voit la conversation et le message non lu.
    api_client.force_authenticate(user=recruiter)
    inbox = api_client.get("/api/v1/messaging/conversations/")
    assert inbox.status_code == status.HTTP_200_OK
    thread = next(item for item in inbox.data["results"] if item["id"] == conversation_id)
    assert thread["unread_count"] == 1
    assert thread["other_participant"]["id"] == candidate.id

    unread = api_client.get("/api/v1/messaging/conversations/unread_count/")
    assert unread.data["unread_count"] == 1

    reply = api_client.post(
        f"/api/v1/messaging/conversations/{conversation_id}/messages/",
        {"body": "Bonjour Amina, avec plaisir. Mon WhatsApp est le +237 699 00 11 22."},
        format="json",
    )
    assert reply.status_code == status.HTTP_201_CREATED
    assert reply.data["is_mine"] is True

    # Le candidat lit le fil et marque les messages comme lus.
    api_client.force_authenticate(user=candidate)
    messages = api_client.get(f"/api/v1/messaging/conversations/{conversation_id}/messages/")
    assert messages.status_code == status.HTTP_200_OK
    assert len(messages.data) == 2
    assert messages.data[0]["is_mine"] is True

    read = api_client.post(f"/api/v1/messaging/conversations/{conversation_id}/read/")
    assert read.status_code == status.HTTP_200_OK
    assert read.data["marked_read"] == 1

    # Une notification a été créée pour chaque destinataire.
    api_client.force_authenticate(user=recruiter)
    notifs = api_client.get("/api/v1/notifications/?unread=true")
    assert any(n["notification_type"] == "MESSAGE" for n in notifs.data["results"])


@pytest.mark.django_db
def test_chat_supports_attachment(api_client, demo_actors, settings, tmp_path):
    settings.MEDIA_ROOT = str(tmp_path)
    candidate = demo_actors["candidate"]
    recruiter = demo_actors["recruiter"]

    api_client.force_authenticate(user=candidate)
    start = api_client.post(
        "/api/v1/messaging/conversations/",
        {"participant_id": recruiter.id, "message": "Voici mon dossier."},
        format="json",
    )
    conversation_id = start.data["id"]

    attachment = SimpleUploadedFile("dossier.pdf", b"%PDF-1.4 test", content_type="application/pdf")
    sent = api_client.post(
        f"/api/v1/messaging/conversations/{conversation_id}/messages/",
        {"body": "Pièce jointe : mon dossier.", "attachment": attachment},
        format="multipart",
    )
    assert sent.status_code == status.HTTP_201_CREATED
    assert sent.data["attachment"]
    assert sent.data["attachment"].endswith(".pdf")


@pytest.mark.django_db
def test_messaging_isolated_to_participants(api_client, demo_actors):
    candidate = demo_actors["candidate"]
    recruiter = demo_actors["recruiter"]
    provider = demo_actors["provider"]

    api_client.force_authenticate(user=candidate)
    start = api_client.post(
        "/api/v1/messaging/conversations/",
        {"participant_id": recruiter.id, "message": "Bonjour"},
        format="json",
    )
    conversation_id = start.data["id"]

    # Un tiers ne peut ni lire le fil ni écrire dedans.
    api_client.force_authenticate(user=provider)
    forbidden_read = api_client.get(
        f"/api/v1/messaging/conversations/{conversation_id}/messages/"
    )
    assert forbidden_read.status_code == status.HTTP_404_NOT_FOUND
    forbidden_write = api_client.post(
        f"/api/v1/messaging/conversations/{conversation_id}/messages/",
        {"body": "Intrusion"},
        format="json",
    )
    assert forbidden_write.status_code == status.HTTP_404_NOT_FOUND

    # Un prestataire peut échanger avec un recruteur (demande de service).
    service_chat = api_client.post(
        "/api/v1/messaging/conversations/",
        {"participant_id": recruiter.id, "message": "Bonjour, à propos de la prestation."},
        format="json",
    )
    assert service_chat.status_code == status.HTTP_201_CREATED
    assert service_chat.data["other_participant"]["id"] == recruiter.id

    # Un administrateur ne participe pas aux conversations privées.
    api_client.force_authenticate(user=demo_actors["admin"])
    admin_chat = api_client.post(
        "/api/v1/messaging/conversations/",
        {"participant_id": candidate.id},
        format="json",
    )
    assert admin_chat.status_code == status.HTTP_400_BAD_REQUEST

    # On ne peut pas s'écrire à soi-même.
    api_client.force_authenticate(user=candidate)
    self_start = api_client.post(
        "/api/v1/messaging/conversations/",
        {"participant_id": candidate.id},
        format="json",
    )
    assert self_start.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.django_db
def test_primesearch_display_labels_and_ranking(api_client, demo_actors):
    res = api_client.post(
        "/api/v1/ai/primesearch/",
        {"query": "Je cherche un stage en informatique à Yaoundé sans expérience."},
        format="json",
    )
    assert res.status_code == status.HTTP_200_OK
    # Le guide reste présent même si le LLM est momentanément indisponible.
    assert res.data["ai_guidance"]
    assert res.data["ai_guidance"].get("summary")

    chips = res.data["criteria_display"]
    labels = {chip["key"]: chip for chip in chips}
    assert labels["opportunity_type"]["value"] == "Stage"
    assert labels["location"]["value"] == "Yaoundé"
    assert labels["experience_level"]["value"].startswith("Sans expérience")
    assert labels["domain"]["value"] == "Informatique & Numérique"
    # Aucun nom technique brut ne doit fuiter dans l'interface.
    assert all("_" not in chip["label"] for chip in chips)
    assert all("_" not in str(chip.get("value", "")) for chip in chips)

    assert res.data["count"] >= 1
    assert res.data["total_found"] >= 1
    assert res.data["relaxed"] is False
    assert res.data["notice"] is None
    # Les résultats sont typés et datés de façon exploitable.
    first = res.data["results"][0]
    assert first["opportunity_type"] == "STAGE"
    assert "company" in first


@pytest.mark.django_db
def test_primesearch_relaxes_when_no_exact_match(api_client, demo_actors):
    res = api_client.post(
        "/api/v1/ai/primesearch/",
        {"query": "Stage marketing à Kribi"},
        format="json",
    )
    assert res.status_code == status.HTTP_200_OK
    assert res.data["relaxed"] is True
    assert res.data["total_found"] == 0
    assert res.data["count"] >= 1
    assert res.data["removed_criteria"]
    assert res.data["notice"] and "élargie" in res.data["notice"]
    # La recherche élargie reste cohérente avec le type demandé.
    assert all(item["opportunity_type"] == "STAGE" for item in res.data["results"])


@pytest.mark.django_db
def test_primesearch_validates_query_and_limit(api_client, demo_actors):
    empty = api_client.post("/api/v1/ai/primesearch/", {"query": "  "}, format="json")
    assert empty.status_code == status.HTTP_400_BAD_REQUEST

    limited = api_client.post(
        "/api/v1/ai/primesearch/",
        {"query": "stage informatique", "limit": 1},
        format="json",
    )
    assert limited.status_code == status.HTTP_200_OK
    assert limited.data["count"] <= 1

@pytest.mark.django_db
def test_primematch_explains_related_skills_and_weights(api_client, demo_actors):
    """PrimeMatch : une compétence proche est créditée et chaque point est justifié."""
    drf = Skill.objects.create(name="Django REST Framework", category="Backend")
    job = demo_actors["job"]
    job.required_skills.set([drf])

    api_client.force_authenticate(user=demo_actors["candidate"])
    res = api_client.get(f"/api/v1/ai/primematch/{job.slug}/")
    assert res.status_code == status.HTTP_200_OK

    data = res.data
    assert data["breakdown"]["skills_score"] == 75.0
    assert data["skill_evidence"][0]["match"] == "proche"
    assert data["skill_evidence"][0]["credit"] == 75
    assert data["related_skills"][0]["candidate"] == "Django"
    assert data["related_skills"][0]["required"] == "Django REST Framework"
    assert sum(data["weights"].values()) == 100
    assert 0 < data["confidence"] <= 100
    assert data["advice"]


@pytest.mark.django_db
def test_primesearch_supports_phrases_and_exclusions(api_client, demo_actors):
    """PrimeSearch : guillemets pour une expression exacte, « - » pour exclure."""
    res = api_client.post(
        "/api/v1/ai/primesearch/",
        {"query": 'stage "développement web" -marketing'},
        format="json",
    )
    assert res.status_code == status.HTTP_200_OK

    criteria = res.data["extracted_criteria"]
    assert criteria["phrases"] == ["développement web"]
    assert criteria["exclude_keywords"] == ["marketing"]
    assert res.data["count"] >= 1
    labels = {chip["key"]: chip for chip in res.data["criteria_display"]}
    assert labels["phrases"]["values"] == ["développement web"]
    assert labels["exclude_keywords"]["values"] == ["marketing"]


@pytest.mark.django_db
def test_primeinterview_structured_output_and_star_evaluation(api_client, demo_actors):
    """PrimeInterview : questions structurées par métier et grille STAR explicite."""
    api_client.force_authenticate(user=demo_actors["candidate"])
    res = api_client.post(
        "/api/v1/ai/primeinterview/questions/",
        {"role_title": "Community Manager"},
        format="json",
    )
    assert res.status_code == status.HTTP_200_OK

    data = res.data
    assert data["method"] == "Entretien structuré + STAR"
    assert data["job_family"]["id"] == "marketing"
    assert len(data["questions"]) >= 5
    assert all(q["expected_points"] for q in data["questions"])
    assert any(q["category"] == "Compétences techniques" for q in data["questions"])
    assert data["preparation_tips"]

    first = data["questions"][0]
    eval_res = api_client.post(
        "/api/v1/ai/primeinterview/evaluate/",
        {
            "question": first["question"],
            "answer": (
                "Lors de mon stage, l'objectif était de lancer une campagne pour 300 clients. "
                "J'ai analysé l'audience, préparé un calendrier de contenus et coordonné "
                "le graphiste. Résultat : 40% de demandes supplémentaires en un mois."
            ),
            "expected_points": first["expected_points"],
        },
        format="json",
    )
    assert eval_res.status_code == status.HTTP_200_OK
    evaluation = eval_res.data
    assert set(evaluation["criteria"]) == {
        "clarte",
        "structure_star",
        "impact_concret",
        "pertinence",
        "appropriation",
    }
    assert evaluation["star_breakdown"]["action"]["detected"] is True
    assert evaluation["star_breakdown"]["resultat"]["detected"] is True
    assert evaluation["overall_score"] >= 60
    assert evaluation["improvements"]
    assert len(evaluation["model_outline"]) >= 4

@pytest.mark.django_db
def test_primesearch_extracts_salary_and_relaxes(api_client, demo_actors):
    """PrimeSearch : un salaire minimum est extrait, filtré puis retiré si besoin."""
    from ai_engine.primesearch import parse_natural_query

    criteria = parse_natural_query("Développeur Python à Yaoundé au moins 300k FCFA")
    assert criteria["salary_min"] == 300000
    assert not any(token.startswith("300") for token in criteria["keywords"])

    job = demo_actors["job"]
    job.salary_min = 250000
    job.salary_max = 450000
    job.save(update_fields=["salary_min", "salary_max"])

    res = api_client.post(
        "/api/v1/ai/primesearch/",
        {"query": "Développeur Python 300k FCFA"},
        format="json",
    )
    assert res.status_code == status.HTTP_200_OK
    assert res.data["extracted_criteria"]["salary_min"] == 300000
    assert res.data["relaxed"] is False
    assert res.data["removed_criteria"] == []
    assert job.slug in [item["slug"] for item in res.data["results"]]

    other = api_client.post(
        "/api/v1/ai/primesearch/",
        {"query": "Développeur Python 900k FCFA"},
        format="json",
    )
    assert other.status_code == status.HTTP_200_OK
    assert other.data["relaxed"] is True
    assert "Salaire" in other.data["removed_criteria"]
