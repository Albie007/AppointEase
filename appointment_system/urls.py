"""
Main URL configuration for appointment_system project.
"""
from django.contrib import admin
from django.urls import path, include, re_path
from django.conf import settings
from django.conf.urls.static import static
from core import views as core_views

handler404 = 'core.views.error_404'
handler403 = 'core.views.error_403'

urlpatterns = [
    re_path(r'^django-admin(?:/.*)?$', core_views.admin_entrypoint, name='admin_entrypoint'),
    path('django-superuser/', admin.site.urls),
    path('', include('core.urls')),
    path('accounts/', include('accounts.urls')),
    path('appointments/', include('appointments.urls')),
    path('services/', include('services.urls')),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
