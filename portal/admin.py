from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Application, Category, CompanyProfile, Job, StudentProfile, User


@admin.register(User)
class PortalUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (("Portal", {"fields": ("role",)}),)
    list_display = ("username", "email", "role", "is_active")
    list_filter = ("role", "is_active")


admin.site.register([Category, CompanyProfile, StudentProfile])
admin.site.register(Job, list_display=("title", "company", "category", "openings", "is_open"))
admin.site.register(Application, list_display=("student", "job", "status", "match_score", "applied_at"))
