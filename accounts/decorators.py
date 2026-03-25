"""
Custom decorators for role-based access control.
"""
from functools import wraps
from django.shortcuts import redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.views.decorators.cache import never_cache

from .models import ServiceProviderProfile


def _redirect_for_role(user):
    """Return role-specific landing route."""
    if user.role == 'ADMIN':
        return redirect('accounts:admin_dashboard')
    if user.role == 'PROVIDER':
        try:
            profile = user.provider_profile
            if profile.verification_status == 'APPROVED':
                return redirect('accounts:provider_dashboard')
            return redirect('accounts:provider_pending')
        except ServiceProviderProfile.DoesNotExist:
            return redirect('accounts:provider_profile_setup')
    return redirect('accounts:user_dashboard')


def admin_required(view_func):
    """Decorator that requires the user to be an Admin."""
    @wraps(view_func)
    @never_cache
    @login_required
    def _wrapped_view(request, *args, **kwargs):
        if request.user.role != 'ADMIN':
            messages.error(request, 'Access denied. Admin privileges required.')
            return _redirect_for_role(request.user)
        return view_func(request, *args, **kwargs)
    return _wrapped_view


def provider_required(view_func):
    """Decorator that requires the user to be an approved Service Provider."""
    @wraps(view_func)
    @never_cache
    @login_required
    def _wrapped_view(request, *args, **kwargs):
        if request.user.role != 'PROVIDER':
            messages.error(request, 'Access denied. Service Provider privileges required.')
            return _redirect_for_role(request.user)
        if request.user.is_suspended:
            messages.error(request, 'Your account has been suspended. Please contact admin.')
            return redirect('accounts:login')
        # Check if provider profile exists and is approved
        try:
            profile = request.user.provider_profile
            if profile.verification_status != 'APPROVED':
                messages.warning(request, 'Your provider account is pending approval or has been rejected.')
                return redirect('accounts:provider_pending')
        except Exception:
            messages.warning(request, 'Please complete your provider profile first.')
            return redirect('accounts:provider_profile_setup')
        return view_func(request, *args, **kwargs)
    return _wrapped_view


def user_required(view_func):
    """Decorator that requires the user to be a regular User."""
    @wraps(view_func)
    @never_cache
    @login_required
    def _wrapped_view(request, *args, **kwargs):
        if request.user.role != 'USER':
            messages.error(request, 'Access denied. User privileges required.')
            return _redirect_for_role(request.user)
        if request.user.is_suspended:
            messages.error(request, 'Your account has been suspended. Please contact admin.')
            return redirect('accounts:login')
        return view_func(request, *args, **kwargs)
    return _wrapped_view


def not_suspended(view_func):
    """Decorator that checks if user is not suspended."""
    @wraps(view_func)
    @never_cache
    @login_required
    def _wrapped_view(request, *args, **kwargs):
        if request.user.is_suspended:
            messages.error(request, 'Your account has been suspended.')
            return redirect('accounts:login')
        return view_func(request, *args, **kwargs)
    return _wrapped_view


def authenticated_required(view_func):
    """Decorator for authenticated pages that should not be cached."""
    @wraps(view_func)
    @never_cache
    @login_required
    def _wrapped_view(request, *args, **kwargs):
        return view_func(request, *args, **kwargs)
    return _wrapped_view
