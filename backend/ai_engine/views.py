from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import CandidateProfile, UserRole
from accounts.permissions import IsCandidate, IsRecruiter
from opportunities.models import Opportunity
from opportunities.serializers import OpportunitySerializer
from .geolocation import geocode_city, haversine_km, reverse_geocode
from .primeassistant import generate_role_advice
from .primecareer import recommend_career_paths
from .primecv import analyze_and_enhance_cv
from .primeinterview import evaluate_interview_answer, generate_interview_questions
from .primematch import compute_match_score
from .primesearch import execute_prime_search


class PrimeMatchOpportunityView(APIView):
    """Calcule le score de compatibilité détaillé entre le candidat connecté et une offre."""

    permission_classes = [IsCandidate]

    def get(self, request, slug):
        opportunity = Opportunity.objects.filter(slug=slug).first()
        if not opportunity:
            return Response({"detail": "Opportunité introuvable."}, status=status.HTTP_404_NOT_FOUND)
        profile, _ = CandidateProfile.objects.get_or_create(user=request.user)
        return Response(compute_match_score(profile, opportunity))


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
            match = compute_match_score(profile, opp)
            scored.append(
                {
                    "opportunity": OpportunitySerializer(opp, context={"request": request}).data,
                    "primematch": match,
                }
            )
        scored.sort(key=lambda item: item["primematch"]["total_score"], reverse=True)
        return Response(scored[:15])


class PrimeCVView(APIView):
    """PrimeCV : analyse, structuration et adaptation de CV."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        raw_text = request.data.get("raw_text", "")
        headline = request.data.get("headline", "")
        experiences = request.data.get("experiences", [])
        skills = request.data.get("skills", [])
        opportunity_slug = request.data.get("opportunity_slug")

        if request.user.role == UserRole.CANDIDAT and hasattr(request.user, "candidate_profile"):
            profile = request.user.candidate_profile
            if not headline:
                headline = profile.headline
            if not experiences:
                experiences = profile.experiences
            if not skills:
                skills = [s.name for s in profile.skills.all()]

        target_opp = None
        if opportunity_slug:
            target_opp = Opportunity.objects.filter(slug=opportunity_slug).first()

        result = analyze_and_enhance_cv(
            raw_text=raw_text,
            headline=headline,
            experiences=experiences,
            skills=skills,
            target_opportunity=target_opp,
        )
        return Response(result)


class PrimeCareerView(APIView):
    """PrimeCareer : orientation professionnelle et analyse d'écarts de compétences."""

    permission_classes = [IsCandidate]

    def post(self, request):
        profile, _ = CandidateProfile.objects.get_or_create(user=request.user)
        goal = request.data.get("goal", "")
        return Response(recommend_career_paths(profile, goal=goal))


class PrimeInterviewQuestionsView(APIView):
    """PrimeInterview : génération de questions d'entretien ciblées."""

    permission_classes = [permissions.IsAuthenticated]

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

    def post(self, request):
        question = request.data.get("question", "")
        answer = request.data.get("answer", "")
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

    def post(self, request):
        query = request.data.get("query", "").strip()
        if not query:
            return Response(
                {"detail": "Veuillez saisir une requête en langage naturel."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        criteria, qs = execute_prime_search(query)
        results = OpportunitySerializer(qs[:25], many=True, context={"request": request}).data
        return Response(
            {
                "query": query,
                "extracted_criteria": criteria,
                "count": len(results),
                "results": results,
            }
        )


class PrimeAssistantView(APIView):
    """PrimeAssistant : conseils et orientations adaptés au rôle (Visiteur, Candidat, Recruteur, Prestataire, Admin)."""

    permission_classes = [permissions.AllowAny]

    def post(self, request):
        question = request.data.get("question", "")
        return Response(generate_role_advice(request.user, question=question))


class GeocodeView(APIView):
    """Géocodage gratuit d'une ville/adresse via référentiel local + OpenStreetMap Nominatim."""

    permission_classes = [permissions.AllowAny]

    def get(self, request):
        query = request.query_params.get("q", "").strip()
        if not query:
            return Response({"detail": "Paramètre ?q= requis."}, status=status.HTTP_400_BAD_REQUEST)
        return Response(geocode_city(query))


class ReverseGeocodeView(APIView):
    """Géocodage inversé gratuit (lat/lon -> ville) + calcul de distance vers les offres."""

    permission_classes = [permissions.AllowAny]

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
