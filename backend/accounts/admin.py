from django.contrib import admin
from .models import CandidateProfile, CompanyProfile, ProviderProfile, Skill, User

admin.site.register(User)
admin.site.register(Skill)
admin.site.register(CandidateProfile)
admin.site.register(CompanyProfile)
admin.site.register(ProviderProfile)
