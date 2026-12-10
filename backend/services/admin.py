from django.contrib import admin
from .models import ServiceOffering, ServiceRequest

admin.site.register(ServiceOffering)
admin.site.register(ServiceRequest)
