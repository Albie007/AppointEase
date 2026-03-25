"""
Core views - Home page, admin entrypoint, error pages.
"""
from django.shortcuts import render, redirect
from services.models import ServiceCategory
from accounts.models import ServiceProviderProfile


def home(request):
    """Public home page."""
    if request.user.is_authenticated:
        role = request.user.role
        if role == 'ADMIN':
            return redirect('accounts:admin_dashboard')
        elif role == 'PROVIDER':
            try:
                profile = request.user.provider_profile
                if profile.verification_status == 'APPROVED':
                    return redirect('accounts:provider_dashboard')
                else:
                    return redirect('accounts:provider_pending')
            except Exception:
                return redirect('accounts:provider_profile_setup')
        else:
            return redirect('accounts:user_dashboard')

    category_queryset = ServiceCategory.objects.filter(is_active=True)
    provider_queryset = ServiceProviderProfile.objects.filter(
        verification_status='APPROVED',
        user__is_suspended=False
    ).select_related('user', 'service_category')

    categories = category_queryset[:6]
    providers = provider_queryset[:6]
    return render(request, 'core/home.html', {
        'categories': categories,
        'providers': providers,
        'total_categories': category_queryset.count(),
        'total_providers': provider_queryset.count(),
    })


def admin_entrypoint(request):
    """Replace the stock Django admin URL with the custom admin flow."""
    if request.user.is_authenticated:
        if request.user.role == 'ADMIN':
            return redirect('accounts:admin_dashboard')
        return redirect('core:home')
    return redirect('accounts:login')


def error_404(request, exception):
    return render(request, 'errors/404.html', status=404)


def error_403(request, exception):
    return render(request, 'errors/403.html', status=403)
