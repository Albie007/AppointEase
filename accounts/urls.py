"""
URL configuration for accounts app.
"""
from django.urls import path
from . import views

app_name = 'accounts'

urlpatterns = [
    # Authentication
    path('register/', views.register_user, name='register'),
    path('register/provider/', views.register_provider, name='register_provider'),
    path('login/', views.login_view, name='login'),
    path('login/provider/', views.provider_login_view, name='provider_login'),
    path('logout/', views.logout_view, name='logout'),

    # Provider
    path('provider/pending/', views.provider_pending, name='provider_pending'),
    path('provider/setup/', views.provider_profile_setup, name='provider_profile_setup'),
    path('provider/dashboard/', views.provider_dashboard, name='provider_dashboard'),
    path('provider/profile/edit/', views.provider_edit_profile, name='provider_edit_profile'),

    # User
    path('dashboard/', views.user_dashboard, name='user_dashboard'),
    path('profile/edit/', views.edit_profile, name='edit_profile'),

    # Admin
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('admin/users/', views.admin_users, name='admin_users'),
    path('admin/users/<int:user_id>/', views.admin_user_detail, name='admin_user_detail'),
    path('admin/users/<int:user_id>/suspend/', views.admin_suspend_user, name='admin_suspend_user'),
    path('admin/providers/', views.admin_providers, name='admin_providers'),
    path('admin/providers/<int:provider_id>/', views.admin_provider_detail, name='admin_provider_detail'),
    path('admin/providers/<int:provider_id>/verify/', views.admin_verify_provider, name='admin_verify_provider'),
    path('admin/categories/', views.admin_categories, name='admin_categories'),
    path('admin/categories/create/', views.admin_category_create, name='admin_category_create'),
    path('admin/categories/<int:category_id>/edit/', views.admin_category_edit, name='admin_category_edit'),
    path('admin/categories/<int:category_id>/delete/', views.admin_category_delete, name='admin_category_delete'),
    path('admin/appointments/', views.admin_all_appointments, name='admin_all_appointments'),
    path('admin/appointments/<int:appointment_id>/', views.admin_appointment_detail, name='admin_appointment_detail'),
    path('admin/appointments/<int:appointment_id>/update/', views.admin_update_appointment, name='admin_update_appointment'),
]
