"""
Admin registration for accounts app.
"""
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import CustomUser, ServiceProviderProfile


@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    list_display = ['username', 'email', 'role', 'is_verified', 'is_suspended', 'is_active']
    list_filter = ['role', 'is_verified', 'is_suspended', 'is_active']
    fieldsets = UserAdmin.fieldsets + (
        ('Custom Fields', {'fields': ('role', 'phone', 'is_verified', 'is_suspended', 'profile_picture')}),
    )


@admin.register(ServiceProviderProfile)
class ServiceProviderProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'service_category', 'verification_status', 'experience']
    list_filter = ['verification_status']
    search_fields = ['user__username', 'user__email']
