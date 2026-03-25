"""
URL configuration for appointments app.
"""
from django.urls import path
from . import views

app_name = 'appointments'

urlpatterns = [
    # Provider
    path('availability/', views.manage_availability, name='manage_availability'),
    path('availability/add/', views.add_availability, name='add_availability'),
    path('availability/<int:slot_id>/edit/', views.edit_availability, name='edit_availability'),
    path('availability/<int:slot_id>/delete/', views.delete_availability, name='delete_availability'),
    path('provider/appointments/', views.provider_appointments, name='provider_appointments'),
    path('provider/appointments/<int:appointment_id>/status/', views.update_appointment_status, name='update_appointment_status'),

    # User
    path('providers/', views.browse_providers, name='browse_providers'),
    path('providers/<int:provider_id>/', views.provider_detail, name='provider_detail'),
    path('book/<int:slot_id>/', views.book_appointment, name='book_appointment'),
    path('my/', views.my_appointments, name='my_appointments'),
    path('cancel/<int:appointment_id>/', views.cancel_appointment, name='cancel_appointment'),
]
