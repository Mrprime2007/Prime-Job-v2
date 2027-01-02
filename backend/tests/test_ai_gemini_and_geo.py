"""Tests des intégrations Gemini (PrimeMatch, PrimeCV, PrimeInterview, adaptateur LLM)
et de la géolocalisation Google Maps côté serveur.

Tous les appels HTTP externes sont mockés : aucun réseau réel ni clé réelle n'est utilisé.
"""

import json
import urllib.error
from io import BytesIO
from unittest.mock import MagicMock, patch

import pytest
from rest_framework.test import APIClient

from accounts.models import CompanyProfile, User, UserRole
from accounts.models import CandidateProfile
from ai_engine import geolocation, llm_adapter
from ai_engine.primecv import analyze_and_enhance_cv
from ai_engine.primeinterview import evaluate_interview_answer, generate_interview_questions
from ai_engine.primematch import compute_match_score
from opportunities.models import Opportunity


@pytest.fixture(autouse=True)
def _clean_settings(settings):
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    settings.AI_PROVIDER = "local"  # Par défaut aucun appel réseau réel en test
    settings.AI_PROVIDER_API_KEY = "test-gemini-key-123"
    settings.AI_MODEL_NAME = "gemini-3.1-flash-lite"
    settings.GOOGLE_MAPS_API_KEY = ""
    settings.PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
    llm_adapter._set_meta("local")
    yield


def _http_error(code: int, message: str = "error") -> urllib.error.HTTPError:
    payload = json.dumps({"error": {"message": message, "code": code}}).encode("utf-8")
    return urllib.error.HTTPError("https://example.test", code, "err", hdrs=None, fp=BytesIO(payload))


def _gemini_http_response(text: str, thought_text: str = "", finish_reason: str = "STOP"):
    parts = []
    if thought_text:
        parts.append({"thought": True, "text": thought_text})
    parts.append({"text": text})
    body = {
        "candidates": [
            {
                "finishReason": finish_reason,
                "content": {"parts": parts},
            }
        ]
    }
    resp = MagicMock()
    resp.read.return_value = json.dumps(body).encode("utf-8")
    resp.__enter__.return_value = resp
    resp.__exit__.return_value = False
    return resp


# ---------------------------------------------------------------------------
# Adaptateur LLM Gemini
# ---------------------------------------------------------------------------


def test_extract_json_handles_fences_and_prose():
    raw = 'Voici le résultat :\n```json\n{"message": "Bonjour {monde}", "priorities": ["a", "b"]}\n```\nMerci.'
    parsed = llm_adapter._extract_json(raw)
    assert parsed == {"message": "Bonjour {monde}", "priorities": ["a", "b"]}
    assert llm_adapter._extract_json("pas de json") is None


def test_gemini_adapter_ignores_thought_parts_and_uses_key_query_param(settings):
    settings.AI_PROVIDER = "gemini"
    captured = {}

    def fake_urlopen(req, timeout=None):
        captured["url"] = req.full_url
        captured["headers"] = {k.lower(): v for k, v in req.header_items()}
        captured["body"] = json.loads(req.data.decode("utf-8"))
        # La partie thought contient de l'accolade parasite qui corromprait le JSON
        return _gemini_http_response(
            '{"message": "Conseil Gemini valide", "priorities": ["p1", "p2"]}',
            thought_text='Je réfléchis... {"fake": 1}',
        )

    with patch("urllib.request.urlopen", side_effect=fake_urlopen):
        res = llm_adapter.try_llm_json("system", "user")

    assert res == {"message": "Conseil Gemini valide", "priorities": ["p1", "p2"]}
    assert llm_adapter.get_last_llm_meta()["ai_source"] == "gemini"
    assert "key=test-gemini-key-123" in captured["url"]
    assert "x-goog-api-key" not in captured["headers"]
    assert captured["body"]["generationConfig"]["maxOutputTokens"] >= 1024
    assert captured["body"]["generationConfig"]["responseMimeType"] == "application/json"


def test_gemini_adapter_falls_back_to_next_model_on_429(settings):
    settings.AI_PROVIDER = "gemini"
    calls = []

    def fake_urlopen(req, timeout=None):
        calls.append(req.full_url)
        if "gemini-3.1-flash-lite" in req.full_url:
            raise _http_error(429, "Quota exceeded")
        return _gemini_http_response('{"ok": true, "model": "fallback"}')

    with patch("urllib.request.urlopen", side_effect=fake_urlopen):
        res = llm_adapter.try_llm_json("system", "user")

    assert res == {"ok": True, "model": "fallback"}
    assert len(calls) == 2
    meta = llm_adapter.get_last_llm_meta()
    assert meta["ai_source"] == "gemini"
    assert meta["ai_model"] == "gemini-2.5-flash-lite"


def test_gemini_adapter_auth_error_stops_and_returns_local_meta(settings):
    settings.AI_PROVIDER = "gemini"
    calls = []

    def fake_urlopen(req, timeout=None):
        calls.append(1)
        raise _http_error(400, "API key not valid. Please pass a valid API key. API_KEY_INVALID")

    with patch("urllib.request.urlopen", side_effect=fake_urlopen):
        res = llm_adapter.try_llm_json("system", "user")

    assert res is None
    assert len(calls) == 1  # Pas de boucle inutile sur 4 modèles pour une clé invalide (même en HTTP 400)
    meta = llm_adapter.get_last_llm_meta()
    assert meta["ai_source"] == "local"
    assert "400" in (meta["ai_error"] or "")


# ---------------------------------------------------------------------------
# PrimeMatch : coach Gemini uniquement sur le détail (pas de N+1)
# ---------------------------------------------------------------------------


def _make_profile_and_opp():
    recruter = User.objects.create_user(
        email="rec.ai@example.cm", password="Passw0rd!2026", role=UserRole.RECRUTEUR, city="Douala"
    )
    company = CompanyProfile.objects.create(owner=recruter, name="Agro SARL", city="Douala")
    opp = Opportunity.objects.create(
        title="Commercial terrain",
        slug="commercial-terrain-ai-test",
        company=company,
        created_by=recruter,
        description="Prospection B2B, negociation, gestion portefeuille clients.",
        domain="Commerce",
        location_city="Douala",
        contract_type="CDI",
        experience_level="junior",
        status="publiee",
    )
    cand = User.objects.create_user(
        email="cand.ai@example.cm", password="Passw0rd!2026", role=UserRole.CANDIDAT, city="Douala"
    )
    profile, _ = CandidateProfile.objects.get_or_create(user=cand, defaults={"headline": "Vendeur"})
    return profile, opp


@pytest.mark.django_db
def test_primematch_list_mode_never_calls_llm_and_detail_calls_once():
    profile, opp = _make_profile_and_opp()

    with patch("ai_engine.primematch.try_llm_json") as mock_llm:
        res_list = compute_match_score(profile, opp)
        res_explicit = compute_match_score(profile, opp, include_ai_coach=False)
        assert mock_llm.call_count == 0
        assert res_list["ai_source"] == "local"
        assert res_explicit["ai_source"] == "local"
        assert "ai_coach" not in res_list

    def fake_try_llm(*args, **kwargs):
        llm_adapter._set_meta("gemini", ai_model="gemini-3.1-flash-lite")
        return {"message": "Mettez en avant la prospection.", "priorities": ["Cibler B2B"]}

    with patch("ai_engine.primematch.try_llm_json", side_effect=fake_try_llm) as mock_llm:
        res_detail = compute_match_score(profile, opp, include_ai_coach=True)
        assert mock_llm.call_count == 1
        assert res_detail["ai_source"] == "gemini"
        assert res_detail["ai_coach"]["message"] == "Mettez en avant la prospection."
        # Le score déterministe ne change pas entre mode liste et mode détail
        assert res_detail["total_score"] == res_list["total_score"]


# ---------------------------------------------------------------------------
# PrimeCV : résumé, titre, compétences et puces Gemini injectés dans cv_document
# ---------------------------------------------------------------------------


def test_primecv_gemini_text_is_injected_into_final_cv_document():
    llm_payload = {
        "improved_headline": "Commercial terrain orienté résultats et fidélisation B2B",
        "improved_summary": (
            "Vendeur expérimenté disposant de deux années de pratique en gestion de point de vente. "
            "Reconnu pour la rigueur du suivi des stocks et la qualité de la relation client à Douala."
        ),
        "extracted_skills": ["Vente", "Gestion de stock", "Prospection"],
        "rewritten_experiences": [
            {
                "original": "Vendre",
                "improved": "Développer le portefeuille clients par un accueil conseil personnalisé ; Optimiser la rotation des stocks grâce à un suivi hebdomadaire rigoureux",
                "tip": "Ajouter un indicateur de vente.",
            }
        ],
        "tailoring_tips": ["Mettre en avant la gestion du portefeuille."],
        "recommendations": ["Ajouter vos résultats chiffrés réels."],
    }

    def fake_try_llm(*args, **kwargs):
        llm_adapter._set_meta("gemini", ai_model="gemini-3.1-flash-lite")
        return llm_payload

    with patch("ai_engine.primecv.try_llm_json", side_effect=fake_try_llm):
        res = analyze_and_enhance_cv(
            raw_text="Vendeur chez Boutique Koffi à Douala pendant 2 ans, gestion stock et clients.",
            headline="Vendeur",
            experiences=[
                {"title": "Vendeur", "company": "Boutique Koffi", "period": "2023-2025", "description": "Accueil client et gestion stock."}
            ],
            skills=["Vente", "Gestion de stock"],
            target_role="Commercial terrain",
            contact={"full_name": "Paul Test", "email": "paul@example.cm"},
        )

    assert res["ai_source"] == "gemini"
    doc = res["cv_document"]
    assert doc["ai_source"] == "gemini"
    assert doc["headline"] == llm_payload["improved_headline"]
    assert doc["summary"] == llm_payload["improved_summary"]
    profil_sec = next(s for s in doc["sections"] if s["type"] == "profil")
    assert profil_sec["content"] == llm_payload["improved_summary"]
    exp_sec = next(s for s in doc["sections"] if s["type"] == "experiences")
    assert len(exp_sec["items"][0]["bullets"]) == 2
    assert exp_sec["items"][0]["bullets"][0].startswith("Développer le portefeuille")
    comp_sec = next(s for s in doc["sections"] if s["type"] == "competences")
    all_comp = [item for g in comp_sec["groups"] for item in g["items"]]
    assert "Prospection" in all_comp


def test_primecv_falls_back_cleanly_when_gemini_unavailable():
    def fake_try_llm(*args, **kwargs):
        llm_adapter._set_meta("local", ai_error="timeout")
        return None

    with patch("ai_engine.primecv.try_llm_json", side_effect=fake_try_llm):
        res = analyze_and_enhance_cv(
            raw_text="Vendeur à Douala",
            headline="Vendeur",
            experiences=[{"title": "Vendeur", "company": "K", "description": "Vente comptoir"}],
            target_role="Commercial",
        )
    assert res["ai_source"] == "local"
    assert res["cv_document"]["ai_source"] == "local"
    assert res["cv_document"]["headline"]


# ---------------------------------------------------------------------------
# PrimeInterview : questions enrichies + évaluation IA personnalisée
# ---------------------------------------------------------------------------


def test_primeinterview_questions_accept_list_answer_tips():
    def fake_try_llm(*args, **kwargs):
        llm_adapter._set_meta("gemini", ai_model="gemini-3.1-flash-lite")
        return {
            "questions": [
                {
                    "question": "Racontez une négociation client difficile à Douala.",
                    "answer_tips": ["Décrire le contexte client", "Chiffrer le résultat obtenu"],
                    "follow_up": "Que feriez-vous différemment ?",
                    "star_focus": "Action personnelle",
                }
            ]
        }

    with patch("ai_engine.primeinterview.try_llm_json", side_effect=fake_try_llm):
        res = generate_interview_questions("Commercial terrain", None, "junior")

    assert res["ai_source"] == "gemini"
    q0 = res["questions"][0]
    assert q0["gemini_question"].startswith("Racontez une négociation")
    assert "Chiffrer le résultat" in q0["gemini_tip"]
    assert q0["gemini_follow_up"] == "Que feriez-vous différemment ?"


def test_primeinterview_evaluate_adds_gemini_review_without_changing_star_grid():
    with patch("ai_engine.primeinterview.try_llm_json", return_value=None):
        base = evaluate_interview_answer(
            "Parlez d'un problème résolu.",
            "Chez Boutique Koffi, nous avions des ruptures de stock. J'ai créé un tableau de suivi et relancé les fournisseurs.",
            expected_points=["contexte", "action", "résultat"],
        )
    assert base["ai_source"] == "local"
    assert "ai_review" not in base

    review_payload = {
        "personalized_feedback": "Votre exemple est concret sur le contexte des ruptures, mais le résultat reste à chiffrer.",
        "strengths": ["Action personnelle claire (tableau de suivi)"],
        "improvements": ["Préciser le pourcentage de réduction des ruptures"],
        "model_answer": "Chez Boutique Koffi, face à des ruptures de stock récurrentes [S], j'ai décidé d'améliorer le réapprovisionnement [T] en créant un tableau de suivi des ventes et en relançant les fournisseurs [A], ce qui a réduit les ruptures de [à chiffrer] [R].",
        "follow_up_question": "Comment avez-vous convaincu les fournisseurs de répondre plus vite ?",
    }

    def fake_try_llm(*args, **kwargs):
        llm_adapter._set_meta("gemini", ai_model="gemini-3.1-flash-lite")
        return review_payload

    with patch("ai_engine.primeinterview.try_llm_json", side_effect=fake_try_llm):
        enriched = evaluate_interview_answer(
            "Parlez d'un problème résolu.",
            "Chez Boutique Koffi, nous avions des ruptures de stock. J'ai créé un tableau de suivi et relancé les fournisseurs.",
            expected_points=["contexte", "action", "résultat"],
        )

    assert enriched["ai_source"] == "gemini"
    assert enriched["ai_review"]["follow_up_question"] == review_payload["follow_up_question"]
    assert enriched["overall_score"] == base["overall_score"]
    assert enriched["criteria"] == base["criteria"]


# ---------------------------------------------------------------------------
# Géolocalisation Google Maps serveur + fallbacks
# ---------------------------------------------------------------------------


def test_google_geocode_used_when_key_configured(settings):
    settings.GOOGLE_MAPS_API_KEY = "maps-server-key"
    google_item = {
        "formatted_address": "Bonapriso, Douala, Cameroun",
        "address_components": [
            {"long_name": "Bonapriso", "types": ["sublocality_level_1"]},
            {"long_name": "Douala", "types": ["locality"]},
            {"long_name": "Cameroun", "types": ["country"]},
        ],
        "geometry": {"location": {"lat": 4.0435, "lng": 9.7012}},
    }

    def fake_urlopen(req, timeout=None):
        url = req if isinstance(req, str) else req.full_url
        assert "maps.googleapis.com/maps/api/geocode/json" in url
        assert "key=maps-server-key" in url
        resp = MagicMock()
        resp.read.return_value = json.dumps({"status": "OK", "results": [google_item]}).encode("utf-8")
        resp.__enter__.return_value = resp
        resp.__exit__.return_value = False
        return resp

    with patch("urllib.request.urlopen", side_effect=fake_urlopen):
        res = geolocation.geocode_city("Bonapriso Douala")

    assert res["source"] == "google_maps"
    assert res["city"] == "Douala"
    assert res["country"] == "Cameroun"


def test_geocode_falls_back_to_local_reference_without_key():
    # Douala est dans le référentiel local : aucun appel réseau requis si Google absent et local prioritaire ?
    # Ici sans clé Google, geocode_city tente Nominatim après référentiel local (local_reference immédiat).
    res = geolocation.geocode_city("Douala")
    assert res["source"] == "local_reference"
    assert res["city"] == "Douala"


def test_network_geolocate_uses_google_geolocation_api(settings):
    settings.GOOGLE_MAPS_API_KEY = "maps-server-key"
    calls = []

    def fake_urlopen(req, timeout=None):
        url = req if isinstance(req, str) else req.full_url
        calls.append(url)
        resp = MagicMock()
        if "geolocation/v1/geolocate" in url:
            assert req.get_method() == "POST"
            resp.read.return_value = json.dumps({"location": {"lat": 3.85, "lng": 11.5}, "accuracy": 1200}).encode("utf-8")
        else:
            resp.read.return_value = json.dumps({"status": "ZERO_RESULTS", "results": []}).encode("utf-8")
        resp.__enter__.return_value = resp
        resp.__exit__.return_value = False
        return resp

    with patch("urllib.request.urlopen", side_effect=fake_urlopen):
        with patch.object(geolocation, "reverse_geocode", return_value={"city": "Yaoundé", "country": "Cameroun"}):
            info = geolocation.network_geolocate()

    assert info["source"] == "google_geolocation_api"
    assert info["accuracy_m"] == 1200
    assert info["city"] == "Yaoundé"


@pytest.mark.django_db
def test_geolocate_and_diagnostics_endpoints_permissions_and_payload(settings):
    settings.AI_PROVIDER = "gemini"
    anon = APIClient()
    with patch(
        "ai_engine.views.network_geolocate",
        return_value={"latitude": 3.85, "longitude": 11.5, "city": "Yaoundé", "source": "google_geolocation_api"},
    ):
        res_geo = anon.get("/api/v1/ai/geolocate/")
    assert res_geo.status_code == 200
    assert "nearest_hubs" in res_geo.json()
    assert res_geo.json()["city"] == "Yaoundé"

    # Non autorisé pour un candidat simple
    cand = User.objects.create_user(
        email="cand.diag@example.cm", password="Passw0rd!2026", role=UserRole.CANDIDAT, is_active=True
    )
    cand_client = APIClient()
    cand_client.force_authenticate(cand)
    assert cand_client.get("/api/v1/ai/diagnostics/").status_code == 403

    admin = User.objects.create_user(
        email="admin.diag@example.cm", password="Passw0rd!2026", role=UserRole.ADMIN, is_active=True, is_staff=True
    )
    admin_client = APIClient()
    admin_client.force_authenticate(admin)

    def fake_try_llm(*args, **kwargs):
        llm_adapter._set_meta("gemini", ai_model="gemini-3.1-flash-lite", latency_ms=321)
        return {"status": "ok", "service": "prime-job-ai"}

    with patch("ai_engine.llm_adapter.try_llm_json", side_effect=fake_try_llm):
        # AIDiagnosticsView importe try_llm_json localement depuis .llm_adapter : le patch sur le module fonctionne
        resp = admin_client.get("/api/v1/ai/diagnostics/")

    assert resp.status_code == 200
    data = resp.json()
    assert "ai" in data and "google_maps" in data
    assert data["ai"]["api_key_configured"] is True
    assert data["ai"]["live_ok"] is True
    assert data["ai"]["model_used"] == "gemini-3.1-flash-lite"
    # La clé ne doit jamais apparaître dans la réponse
    assert "test-gemini-key-123" not in json.dumps(data)
    assert "maps-server-key" not in json.dumps(data)
