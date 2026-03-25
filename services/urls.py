"""
URL configuration for services app.
"""
from django.urls import path
from . import views

app_name = 'services'

urlpatterns = [
    path('', views.category_list, name='category_list'),
    path('provider/manage/', views.provider_service_list, name='provider_service_list'),
    path('provider/create/', views.provider_service_create, name='provider_service_create'),
    path('provider/<int:service_id>/edit/', views.provider_service_edit, name='provider_service_edit'),
    path('provider/<int:service_id>/delete/', views.provider_service_delete, name='provider_service_delete'),
    path('<int:category_id>/', views.category_detail, name='category_detail'),
]
