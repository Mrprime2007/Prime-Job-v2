import django_filters
from django.db.models import Q

from .models import ServiceOffering


class ServiceOfferingFilter(django_filters.FilterSet):
    q = django_filters.CharFilter(method="filter_keywords")
    domain = django_filters.CharFilter(field_name="domain", lookup_expr="icontains")
    city = django_filters.CharFilter(field_name="city", lookup_expr="icontains")
    skill = django_filters.CharFilter(method="filter_skill")

    class Meta:
        model = ServiceOffering
        fields = ["pricing_type", "remote_available", "is_active"]

    def filter_keywords(self, queryset, name, value):
        if not value:
            return queryset
        return queryset.filter(
            Q(title__icontains=value)
            | Q(description__icontains=value)
            | Q(domain__icontains=value)
            | Q(skills__name__icontains=value)
        ).distinct()

    def filter_skill(self, queryset, name, value):
        if not value:
            return queryset
        return queryset.filter(skills__name__icontains=value).distinct()
