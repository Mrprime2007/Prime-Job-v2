import json

from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.throttling import ScopedRateThrottle

from accounts.models import CandidateProfile, UserRole
from accounts.permissions import IsAdminRole, IsCandidate, IsRecruiter
from opportunities.models import Opportunity
from opportunities.serializers import OpportunitySerializer
from .geolocation import geocode_city, haversine_km, network_geolocate, reverse_geocode
from .job_families import JOB_FAMILIES, list_job_families
from .llm_adapter import get_last_llm_meta, try_llm_json
from .primeassistant import generate_role_advice
from .primecareer import recommend_career_paths
from .primecoverletter import generate_cover_letter
from .primecv import analyze_and_enhance_cv, list_cv_styles, list_cv_types
from .primeinterview import evaluate_interview_answer, generate_interview_questions
from .primematch import compute_match_score
from .primesearch import (
    describe_criteria,
    execute_prime_search,
    explain_prime_search,
    rank_results,
    relax_prime_search,
)


def _as_list(value):
    """Normalise une entrée chaîne/JSON en liste Python."""
    if value is None or value == "":
        return []
    if isinstance(value, list):
        return value
    if isinstance(value, str):
        try:
            parsed = json.loads(value)
            return parsed if isinstance(parsed, list) else [value]
        except (ValueError, TypeError):
            return [part.strip() for part in value.split(",") if part.strip()]
    return []


def _candidate_context(user, request=None):
    """Retourne le profil candidat et les coordonnées utiles aux générateurs."""
    profile = getattr(user, "candidate_profile", None)
    avatar = getattr(user, "avatar", None)
    photo_url = ""
    if avatar:
        try:
            avatar_url = avatar.url
        except ValueError:
            avatar_url = ""
        if avatar_url:
            photo_url = (
                request.build_absolute_uri(avatar_url)
                if request is not None
                else avatar_url
            )
    contact = {
        "full_name": user.get_full_name().strip() or user.email,
        "email": user.email,
        "phone": getattr(user, "phone", ""),
        "city": getattr(user, "city", ""),
        "portfolio_url": getattr(profile, "portfolio_url", ""),
        "linkedin_url": getattr(profile, "linkedin_url", ""),
        "photo_url": photo_url,
    }
    return profile, contact


class PrimeMatchOpportunityView(APIView):
    """Calcule le score de compatibilité détaillé entre le candidat connecté et une offre."""

    permission_classes = [IsCandidate]

    def get(self, request, slug):
        opportunity = Opportunity.objects.filter(slug=slug).first()
        if not opportunity:
            return Response({"detail": "Opportunité introuvable."}, status=status.HTTP_404_NOT_FOUND)
        profile, _ = CandidateProfile.objects.get_or_create(user=request.user)
        return Response(compute_match_score(profile, opportunity, include_ai_coach=True))


class PrimeMatchRecommendationsView(APIView):
    """Retourne les meilleures offres recommandées pour le candidat connecté avec leur score PrimeMatch."""

    permission_classes = [IsCandidate]

    def get(self, request):
        profile, _ = CandidateProfile.objects.get_or_create(user=request.user)
        opportunities = (
            Opportunity.objects.filter(status=Opportunity.Status.PUBLIEE)
            .select_related("company")
            .prefetch_related("required_skills")
        )
        scored = []
        for opp in opportunities:
            match = compute_match_score(profile, opp, include_ai_coach=False)
            scored.append(
                {
                    "opportunity": OpportunitySerializer(opp, context={"request": request}).data,
                    "primematch": match,
                }
            )
        scored.sort(key=lambda item: item["primematch"]["total_score"], reverse=True)
        return Response(scored[:15])


class PrimeCVView(APIView):
    """PrimeCV : analyse, structuration et adaptation d'un CV au métier visé."""

    permission_classes = [permissions.IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "ai"

    def post(self, request):
        raw_text = request.data.get("raw_text", "")
        headline = request.data.get("headline", "")
        experiences = _as_list(request.data.get("experiences", []))
        skills = _as_list(request.data.get("skills", []))
        education = _as_list(request.data.get("education", []))
        languages = _as_list(request.data.get("languages", []))
        target_role = request.data.get("target_role", "")
        sector = request.data.get("sector", "")
        job_family_id = request.data.get("job_family", "")
        seniority = request.data.get("seniority", "")
        cv_type = request.data.get("cv_type", "")
        cv_style = request.data.get("cv_style", "")
        opportunity_slug = request.data.get("opportunity_slug")

        profile, contact = _candidate_context(request.user, request)
        include_photo = bool(request.data.get("include_photo"))
        if not include_photo:
            contact["photo_url"] = ""

        if profile is not None:
            if not headline:
                headline = profile.headline
            if not experiences:
                experiences = profile.experiences
            if not skills:
                skills = [s.name for s in profile.skills.all()]
            if not education:
                education = profile.education_history
            if not languages:
                languages = profile.languages
        else:
            contact = {"full_name": request.user.get_full_name().strip() or request.user.email}

        target_opp = None
        if opportunity_slug:
            target_opp = Opportunity.objects.filter(slug=opportunity_slug).first()
            if target_opp is not None and not target_role:
                target_role = target_opp.title

        result = analyze_and_enhance_cv(
            raw_text=raw_text,
            headline=headline,
            experiences=experiences,
            skills=skills,
            target_opportunity=target_opp,
            target_role=target_role,
            sector=sector,
            job_family_id=job_family_id,
            seniority=seniority,
            education=education,
            languages=languages,
            contact=contact,
            education_level=getattr(profile, "education_level", ""),
            years_of_experience=getattr(profile, "years_of_experience", None),
            cv_type=cv_type,
            cv_style=cv_style,
            photo_url=contact.get("photo_url", ""),
        )
        return Response(result)


class PrimeCoverLetterView(APIView):
    """PrimeLettre : génération d'une lettre de motivation aux standards internationaux."""

    permission_classes = [permissions.IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "ai"

    def post(self, request):
        data = request.data
        profile, contact = _candidate_context(request.user)

        opportunity_slug = data.get("opportunity_slug")
        opportunity = (
            Opportunity.objects.filter(slug=opportunity_slug).select_related("company").first()
            if opportunity_slug
            else None
        )

        skills = _as_list(data.get("skills", []))
        experiences = _as_list(data.get("experiences", []))
        if profile is not None:
            if not skills:
                skills = [s.name for s in profile.skills.all()]
            if not experiences:
                experiences = profile.experiences

        availability = data.get("availability", "")
        if not availability and profile is not None:
            availability = profile.get_availability_display()

        result = generate_cover_letter(
            candidate_name=data.get("candidate_name") or contact.get("full_name", ""),
            candidate_email=data.get("candidate_email") or contact.get("email", ""),
            candidate_phone=data.get("candidate_phone") or contact.get("phone", ""),
            candidate_city=data.get("candidate_city") or contact.get("city", ""),
            headline=data.get("headline") or getattr(profile, "headline", ""),
            bio=data.get("bio") or getattr(profile, "bio", ""),
            years_of_experience=int(getattr(profile, "years_of_experience", 0) or 0),
            skills=skills,
            experiences=experiences,
            target_role=data.get("target_role", ""),
            company_name=data.get("company_name", ""),
            company_sector=data.get("company_sector", ""),
            company_city=data.get("company_city", ""),
            company_description=data.get("company_description", ""),
            recipient_name=data.get("recipient_name", ""),
            job_family_id=data.get("job_family", ""),
            opportunity=opportunity,
            language=data.get("language", "fr"),
            availability=availability,
            motivation=data.get("motivation", ""),
        )
        return Response(result)


class JobFamilyListView(APIView):
    """Liste les familles de métiers proposées par PrimeCV et PrimeLettre."""

    permission_classes = [permissions.AllowAny]

    def get(self, request):
        return Response(
            {
                "families": list_job_families(),
                "default": "generique",
                "count": len(JOB_FAMILIES),
                "cv_types": list_cv_types(),
                "cv_styles": list_cv_styles(),
            }
        )


class PrimeCareerView(APIView):
    """PrimeCareer : orientation professionnelle et analyse d'écarts de compétences."""

    permission_classes = [IsCandidate]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "ai"

    def post(self, request):
        profile, _ = CandidateProfile.objects.get_or_create(user=request.user)
        goal = request.data.get("goal", "")
        return Response(recommend_career_paths(profile, goal=goal))


class PrimeInterviewQuestionsView(APIView):
    """PrimeInterview : génération de questions d'entretien ciblées."""

    permission_classes = [permissions.IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "ai"

    def post(self, request):
        role_title = request.data.get("role_title", "Développeur Web")
        level = request.data.get("level", "junior")
        opportunity_slug = request.data.get("opportunity_slug")
        opp = (
            Opportunity.objects.filter(slug=opportunity_slug).first()
            if opportunity_slug
            else None
        )
        return Response(generate_interview_questions(role_title=role_title, opportunity=opp, level=level))


class PrimeInterviewEvaluateView(APIView):
    """PrimeInterview : évaluation structurée d'une réponse d'entretien."""

    permission_classes = [permissions.IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "ai"

    def post(self, request):
        question = request.data.get("question", "")
        answer = str(request.data.get("answer", "") or "")
        expected_points = request.data.get("expected_points", [])
        if not answer.strip():
            return Response(
                {"detail": "Veuillez fournir une réponse à évaluer."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(evaluate_interview_answer(question, answer, expected_points))


class PrimeSearchView(APIView):
    """PrimeSearch : recherche d'opportunités en langage naturel."""

    permission_classes = [permissions.AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "ai_public"

    def post(self, request):
        query = (request.data.get("query", "") or "")
        if not isinstance(query, str):
            query = str(query)
        query = query.strip()
        if not query:
            return Response(
                {"detail": "Veuillez saisir une requête en langage naturel."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if len(query) > 500:
            return Response(
                {"detail": "La requête est trop longue (500 caractères max)."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            limit = int(request.data.get("limit", 25))
        except (TypeError, ValueError):
            limit = 25
        limit = max(1, min(limit, 50))

        criteria, qs = execute_prime_search(query)
        total = qs.count()
        relaxed = False
        removed: list = []
        notice = None

        results_qs = qs
        if total == 0:
            results_qs, removed = relax_prime_search(criteria)
            relaxed = results_qs.exists()
            if relaxed:
                notice = (
                    "Aucun résultat exact : la recherche a été élargie"
                    + (f" en retirant {', '.join(removed).lower()}." if removed else ".")
                )
            else:
                notice = "Aucune opportunité publiée ne correspond pour le moment."

        candidates = list(results_qs[:120])
        ranked = rank_results(candidates, criteria)[:limit]
        results = OpportunitySerializer(ranked, many=True, context={"request": request}).data
        criteria_display = describe_criteria(criteria)
        ai_guidance = explain_prime_search(
            query, criteria_display, len(results), notice, relaxed, removed if relaxed else []
        )
        if not ai_guidance:
            # Le guide reste affiché même si le LLM est momentanément indisponible.
            ai_guidance = {
                "summary": (
                    "Critères analysés."
                    if criteria_display
                    else "Voici les opportunités les plus récentes correspondant à votre recherche."
                ),
                "tip": (
                    "Précisez une ville, un métier ou un type de contrat pour affiner les résultats."
                    if len(results) > 0
                    else "Élargissez votre recherche ou créez une alerte pour être informé des nouvelles offres."
                ),
            }

        payload = {
            "query": query,
            "extracted_criteria": criteria,
            "criteria_display": criteria_display,
            "count": len(results),
            "total_found": total,
            "results": results,
            "relaxed": relaxed,
            "removed_criteria": removed if relaxed else [],
            "notice": notice,
        }
        if ai_guidance:
            payload["ai_guidance"] = ai_guidance
        return Response(payload)


class PrimeAssistantView(APIView):
    """PrimeAssistant : conseils et orientations adaptés au rôle (Visiteur, Candidat, Recruteur, Prestataire, Admin)."""

    permission_classes = [permissions.AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "ai_public"

    def post(self, request):
        question = (request.data.get("question", "") or "")
        if not isinstance(question, str):
            question = str(question)
        question = question.strip()
        if len(question) > 2000:
            return Response({"detail": "La question est trop longue (2000 caractères max)."}, status=status.HTTP_400_BAD_REQUEST)
        return Response(generate_role_advice(request.user, question=question))


class GeocodeView(APIView):
    """Géocodage d'une ville/adresse : Google Maps Geocoding API (serveur) puis référentiel local / Nominatim."""

    permission_classes = [permissions.AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "ai_public"

    def get(self, request):
        query = request.query_params.get("q", "").strip()
        if not query:
            return Response({"detail": "Paramètre « q » requis."}, status=status.HTTP_400_BAD_REQUEST)
        return Response(geocode_city(query))


class ReverseGeocodeView(APIView):
    """Géocodage inversé gratuit (lat/lon -> ville) + calcul de distance vers les offres."""

    permission_classes = [permissions.AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "ai_public"

    def get(self, request):
        try:
            lat = float(request.query_params.get("lat", ""))
            lon = float(request.query_params.get("lon", ""))
        except ValueError:
            return Response(
                {"detail": "Paramètres lat et lon numériques requis."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        location_info = reverse_geocode(lat, lon)
        # Ajoute la distance approximative vers les villes d'offres connues
        from .geolocation import CITY_COORDINATES

        nearby_cities = []
        for c_lat, c_lon, city_name, _ in CITY_COORDINATES.values():
            nearby_cities.append({"city": city_name, "distance_km": haversine_km(lat, lon, c_lat, c_lon)})
        nearby_cities.sort(key=lambda x: x["distance_km"])
        location_info["nearest_hubs"] = nearby_cities[:4]
        return Response(location_info)



class GeolocateView(APIView):
    """Géolocalisation réseau (Google Geolocation API côté serveur, sans exposer la clé).

    Repli utile lorsque la géolocalisation GPS du navigateur/WebView est refusée,
    indisponible ou imprécise. La clé Google Maps reste strictement côté backend.
    """

    permission_classes = [permissions.AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "ai_public"

    def get(self, request):
        info = network_geolocate()
        lat, lon = info.get("latitude"), info.get("longitude")
        if isinstance(lat, (int, float)) and isinstance(lon, (int, float)):
            from .geolocation import CITY_COORDINATES

            nearby = [
                {"city": c_name, "distance_km": haversine_km(lat, lon, c_lat, c_lon)}
                for c_lat, c_lon, c_name, _ in CITY_COORDINATES.values()
            ]
            nearby.sort(key=lambda x: x["distance_km"])
            info["nearest_hubs"] = nearby[:4]
        return Response(info)


class AIDiagnosticsView(APIView):
    """Diagnostic admin : vérifie en direct Gemini (Google AI Studio) et Google Maps.

    Réservé aux administrateurs. Ne renvoie jamais les clés, uniquement leur présence,
    le modèle réellement utilisé, la latence et l'erreur éventuelle (sans secret).
    """

    permission_classes = [IsAdminRole]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "ai"

    def get(self, request):
        from django.conf import settings

        from .llm_adapter import try_llm_json as _try_llm

        api_key = (getattr(settings, "AI_PROVIDER_API_KEY", "") or "").strip()
        provider = getattr(settings, "AI_PROVIDER", "local")
        t0 = __import__("time").monotonic()
        llm_res = _try_llm(
            "Tu es un test de connectivité. Réponds uniquement avec un objet JSON valide.",
            'Retourne exactement {"status": "ok", "service": "prime-job-ai"}.',
            max_tokens=1024,
        )
        latency_ms = int((__import__("time").monotonic() - t0) * 1000)
        meta = get_last_llm_meta()
        ai_error = meta.get("ai_error")
        if ai_error and api_key:
            ai_error = str(ai_error).replace(api_key, "***")

        maps_key = (getattr(settings, "GOOGLE_MAPS_API_KEY", "") or "").strip()
        maps_info = {
            "configured": bool(maps_key),
            "ok": False,
            "sample_source": None,
            "detail": "Clé GOOGLE_MAPS_API_KEY non définie : OpenStreetMap + référentiel local actifs (gratuit, fonctionnel).",
        }
        if maps_key:
            sample = geocode_city("Bonapriso, Douala, Cameroun")
            maps_info["sample_source"] = sample.get("source")
            maps_info["sample_city"] = sample.get("city")
            maps_info["ok"] = sample.get("source") == "google_maps"
            if maps_info["ok"]:
                maps_info["detail"] = "Google Maps Geocoding API opérationnelle."
            else:
                maps_info["detail"] = (
                    "Clé présente mais Google Geocoding n'a pas répondu (vérifiez Geocoding API + Geolocation API activées "
                    "et facturation Google Cloud sur la clé). Repli OpenStreetMap actif."
                )

        return Response(
            {
                "ai": {
                    "provider_setting": provider,
                    "api_key_configured": bool(api_key),
                    "configured_model": getattr(settings, "AI_MODEL_NAME", "") or None,
                    "live_ok": bool(llm_res) and meta.get("ai_source") == "gemini",
                    "ai_source": meta.get("ai_source"),
                    "model_used": meta.get("ai_model"),
                    "latency_ms": latency_ms,
                    "error": ai_error,
                    "sample_response": llm_res if isinstance(llm_res, dict) else None,
                },
                "google_maps": maps_info,
            }
        )
