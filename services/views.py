"""
Views for public service discovery and provider service management.
"""
from django.contrib import messages
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render

from accounts.decorators import provider_required
from accounts.models import ServiceProviderProfile

from .forms import ServiceForm
from .models import Service, ServiceCategory


def category_list(request):
    categories = ServiceCategory.objects.filter(is_active=True)
    return render(request, 'services/category_list.html', {'categories': categories})


def category_detail(request, category_id):
    category = get_object_or_404(ServiceCategory, id=category_id, is_active=True)
    providers = ServiceProviderProfile.objects.filter(
        service_category=category,
        verification_status='APPROVED',
        user__is_suspended=False,
    ).select_related('user').distinct()
    return render(request, 'services/category_detail.html', {
        'category': category,
        'providers': providers,
    })


@provider_required
def provider_service_list(request):
    services = Service.objects.filter(provider=request.user).select_related('category')
    paginator = Paginator(services, 10)
    page = request.GET.get('page')
    services_page = paginator.get_page(page)
    return render(request, 'provider/services.html', {'services': services_page})


@provider_required
def provider_service_create(request):
    if request.method == 'POST':
        form = ServiceForm(request.POST)
        if form.is_valid():
            service = form.save(commit=False)
            service.provider = request.user
            service.save()
            messages.success(request, 'Service created successfully.')
            return redirect('services:provider_service_list')
    else:
        form = ServiceForm(initial={'category': getattr(getattr(request.user, 'provider_profile', None), 'service_category_id', None)})
    return render(request, 'provider/service_form.html', {'form': form, 'action': 'Create'})


@provider_required
def provider_service_edit(request, service_id):
    service = get_object_or_404(Service, id=service_id, provider=request.user)
    if request.method == 'POST':
        form = ServiceForm(request.POST, instance=service)
        if form.is_valid():
            form.save()
            messages.success(request, 'Service updated successfully.')
            return redirect('services:provider_service_list')
    else:
        form = ServiceForm(instance=service)
    return render(request, 'provider/service_form.html', {'form': form, 'action': 'Edit', 'service': service})


@provider_required
def provider_service_delete(request, service_id):
    service = get_object_or_404(Service, id=service_id, provider=request.user)
    if request.method == 'POST':
        service.delete()
        messages.success(request, 'Service deleted successfully.')
        return redirect('services:provider_service_list')
    return render(request, 'provider/service_confirm_delete.html', {'service': service})
