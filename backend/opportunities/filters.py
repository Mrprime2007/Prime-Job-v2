from datetime import timedelta
import django_filters
from django.db.models import Q
from django.utils import timezone

from .models import Opportunity


class OpportunityFilter(django_filters.FilterSet):
    """Filtres multicritères pour la recherche avancée d'emplois et de stages."""

    q = django_filters.CharFilter(method="filter_keywords", label="Mots-clés")
    skill = django_filters.CharFilter(method="filter_skill", label="Compétence")
    location = django_filters.CharFilter(method="filter_location", label="Localisation")
    domain = django_filters.CharFilter(field_name="domain", lookup_expr="icontains")
    company = django_filters.CharFilter(field_name="company__slug", lookup_expr="iexact")
    published_days = django_filters.NumberFilter(
        method="filter_published_days", label="Publiée depuis N jours"
    )

    class Meta:
        model = Opportunity
        fields = [
            "opportunity_type",
            "contract_type",
            "internship_type",
            "experience_level",
            "work_mode",
            "status",
        ]

    def filter_keywords(self, queryset, name, value):
        if not value:
            return queryset
        return queryset.filter(
            Q(title__icontains=value)
            | Q(description__icontains=value)
            | Q(missions__icontains=value)
            | Q(domain__icontains=value)
            | Q(company__name__icontains=value)
            | Q(required_skills__name__icontains=value)
        ).distinct()

    def filter_skill(self, queryset, name, value):
        if not value:
            return queryset
        skills = [s.strip() for s in value.split(",") if s.strip()]
        q_obj = Q()
        for s in skills:
            q_obj |= Q(required_skills__name__icontains=s)
        return queryset.filter(q_obj).distinct()

    def filter_location(self, queryset, name, value):
        if not value:
            return queryset
        return queryset.filter(
            Q(location_city__icontains=value) | Q(location_country__icontains=value)
        )

    def filter_published_days(self, queryset, name, value):
        if value is None:
            return queryset
        cutoff = timezone.now() - timedelta(days=int(value))
        return queryset.filter(published_at__gte=cutoff)
