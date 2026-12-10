from django.contrib import admin
from .models import PlatformSetting, Report

admin.site.register(Report)
admin.site.register(PlatformSetting)
