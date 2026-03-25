"""
Views for accounts app - Registration, Login, Logout, Dashboards, Profile.
"""
import datetime

from django.conf import settings
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate, get_user_model
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q, Count
from django.utils import timezone

from .forms import UserRegistrationForm, ProviderRegistrationForm, CustomLoginForm, UserProfileForm, ProviderProfileForm, ServiceCategoryForm
from .models import ServiceProviderProfile
from .decorators import admin_required, provider_required, user_required, authenticated_required
from appointments.models import Appointment, AppointmentSlot, ProviderSchedule
from services.models import ServiceCategory, Service

User = get_user_model()
DEFAULT_AUTH_BACKEND = settings.AUTHENTICATION_BACKENDS[0]


def register_user(request):
    """Registration view for regular users."""
    if request.user.is_authenticated:
        return redirect('core:home')
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user, backend=DEFAULT_AUTH_BACKEND)
            messages.success(request, f'Welcome {user.username}! Your account has been created.')
            return redirect('accounts:user_dashboard')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = UserRegistrationForm()
    return render(request, 'accounts/register_user.html', {'form': form})


def register_provider(request):
    """Registration view for service providers."""
    if request.user.is_authenticated:
        return redirect('core:home')
    categories = ServiceCategory.objects.filter(is_active=True)
    if request.method == 'POST':
        form = ProviderRegistrationForm(request.POST, request.FILES)
        if form.is_valid():
            user = form.save()
            login(request, user, backend=DEFAULT_AUTH_BACKEND)
            messages.success(request, 'Registration successful! Your application is pending admin approval.')
            return redirect('accounts:provider_pending')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = ProviderRegistrationForm()
    return render(request, 'accounts/register_provider.html', {'form': form, 'categories': categories})


def login_view(request):
    """Login view with role-based redirect."""
    return _login_view(request, provider_only=False)


def provider_login_view(request):
    """Dedicated login view for service providers."""
    return _login_view(request, provider_only=True)


def _login_view(request, provider_only=False):
    """Shared login flow with optional provider-only enforcement."""
    if request.user.is_authenticated:
        return redirect_by_role(request.user)
    if request.method == 'POST':
        form = CustomLoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            if provider_only and user.role != 'PROVIDER':
                messages.error(request, 'This login page is only for service providers.')
                return redirect('accounts:provider_login')
            if not provider_only and user.role == 'PROVIDER':
                messages.error(request, 'Providers must sign in through the Provider Login page.')
                return redirect('accounts:provider_login')
            if user.is_suspended:
                messages.error(request, 'Your account has been suspended. Please contact admin.')
                return redirect('accounts:provider_login' if provider_only else 'accounts:login')
            login(request, user)
            if user.role == 'PROVIDER':
                try:
                    profile = user.provider_profile
                    if profile.verification_status == 'PENDING':
                        messages.warning(request, 'Your account is under admin verification.')
                    elif profile.verification_status == 'REJECTED':
                        messages.warning(request, 'Your provider profile was rejected. Please update your details and contact admin.')
                except ServiceProviderProfile.DoesNotExist:
                    pass
            messages.success(request, f'Welcome back, {user.username}!')
            return redirect_by_role(user)
        else:
            messages.error(request, 'Invalid username or password.')
    else:
        form = CustomLoginForm()
    return render(request, 'accounts/login.html', {
        'form': form,
        'provider_portal': provider_only,
    })


def redirect_by_role(user):
    """Returns redirect based on user role."""
    if user.role == 'ADMIN':
        return redirect('accounts:admin_dashboard')
    elif user.role == 'PROVIDER':
        try:
            profile = user.provider_profile
            if profile.verification_status == 'APPROVED':
                return redirect('accounts:provider_dashboard')
            else:
                return redirect('accounts:provider_pending')
        except ServiceProviderProfile.DoesNotExist:
            return redirect('accounts:provider_profile_setup')
    else:
        return redirect('accounts:user_dashboard')


def logout_view(request):
    """Logout view."""
    logout(request)
    request.session.flush()
    messages.success(request, 'You have been logged out successfully.')
    response = redirect('accounts:login')
    response.delete_cookie(settings.SESSION_COOKIE_NAME)
    return response


@authenticated_required
def provider_pending(request):
    """View for providers waiting for approval."""
    if request.user.role != 'PROVIDER':
        return redirect_by_role(request.user)
    try:
        profile = request.user.provider_profile
    except ServiceProviderProfile.DoesNotExist:
        return redirect('accounts:provider_profile_setup')
    return render(request, 'accounts/provider_pending.html', {'profile': profile})


@authenticated_required
def provider_profile_setup(request):
    """View for providers to set up their profile."""
    if request.user.role != 'PROVIDER':
        return redirect_by_role(request.user)
    if request.method == 'POST':
        form = ProviderProfileForm(request.POST, request.FILES)
        if form.is_valid():
            profile = form.save(commit=False)
            profile.user = request.user
            profile.save()
            messages.success(request, 'Profile submitted for review!')
            return redirect('accounts:provider_pending')
    else:
        form = ProviderProfileForm()
    return render(request, 'accounts/provider_profile_setup.html', {'form': form})


# ─── USER DASHBOARD ───────────────────────────────────────────────────────────

@user_required
def user_dashboard(request):
    """Dashboard for regular users."""
    appointments = Appointment.objects.filter(user=request.user).select_related('provider', 'service_category')
    recent_appointments = appointments[:5]
    stats = {
        'total': appointments.count(),
        'pending': appointments.filter(status='PENDING').count(),
        'approved': appointments.filter(status='APPROVED').count(),
        'completed': appointments.filter(status='COMPLETED').count(),
        'cancelled': appointments.filter(status='CANCELLED').count(),
    }
    return render(request, 'user/dashboard.html', {
        'appointments': recent_appointments,
        'stats': stats,
    })


@user_required
def edit_profile(request):
    """View for users to edit their profile."""
    if request.method == 'POST':
        form = UserProfileForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Profile updated successfully!')
            return redirect('accounts:user_dashboard')
    else:
        form = UserProfileForm(instance=request.user)
    return render(request, 'user/edit_profile.html', {'form': form})


# ─── PROVIDER DASHBOARD ────────────────────────────────────────────────────────

@provider_required
def provider_dashboard(request):
    """Dashboard for service providers."""
    appointments = Appointment.objects.filter(provider=request.user).select_related('user', 'service_category', 'service')
    recent_appointments = appointments[:5]
    stats = {
        'total': appointments.count(),
        'pending': appointments.filter(status='PENDING').count(),
        'approved': appointments.filter(status='APPROVED').count(),
        'completed': appointments.filter(status='COMPLETED').count(),
        'cancelled': appointments.filter(status='CANCELLED').count(),
    }
    availability_count = AppointmentSlot.objects.filter(provider=request.user, is_booked=False, date__gte=timezone.localdate()).count()
    has_schedule = ProviderSchedule.objects.filter(provider=request.user, is_active=True).exists()
    service_count = Service.objects.filter(provider=request.user).count()
    today_appointments = appointments.filter(date=timezone.localdate()).exclude(status__in=('REJECTED', 'CANCELLED'))[:5]
    upcoming_appointments = appointments.filter(date__gt=timezone.localdate()).exclude(status__in=('REJECTED', 'CANCELLED'))[:5]
    completed_appointments = appointments.filter(status='COMPLETED')[:5]
    return render(request, 'provider/dashboard.html', {
        'appointments': recent_appointments,
        'stats': stats,
        'availability_count': availability_count,
        'has_schedule': has_schedule,
        'service_count': service_count,
        'pending_request_count': stats['pending'],
        'today_appointments': today_appointments,
        'upcoming_appointments': upcoming_appointments,
        'completed_appointments': completed_appointments,
    })


@provider_required
def provider_edit_profile(request):
    """Provider profile edit view."""
    try:
        profile = request.user.provider_profile
    except ServiceProviderProfile.DoesNotExist:
        profile = None

    if request.method == 'POST':
        form = ProviderProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            p = form.save(commit=False)
            p.user = request.user
            p.save()
            messages.success(request, 'Profile updated successfully!')
            return redirect('accounts:provider_dashboard')
    else:
        form = ProviderProfileForm(instance=profile)
    return render(request, 'provider/edit_profile.html', {'form': form, 'profile': profile})


# ─── ADMIN DASHBOARD ──────────────────────────────────────────────────────────

@admin_required
def admin_dashboard(request):
    """Dashboard for Admin."""
    today = timezone.localdate()
    month_start = today.replace(day=1)
    appointments = Appointment.objects.select_related('user', 'provider', 'service_category')
    provider_profiles = ServiceProviderProfile.objects.select_related('user', 'service_category')
    category_usage = ServiceCategory.objects.annotate(
        provider_count=Count('providers', distinct=True),
        appointment_count=Count('appointments', distinct=True),
    ).order_by('-appointment_count', '-provider_count', 'name')[:5]
    stats = {
        'total_users': User.objects.filter(role='USER').count(),
        'total_providers': User.objects.filter(role='PROVIDER').count(),
        'pending_providers': ServiceProviderProfile.objects.filter(verification_status='PENDING').count(),
        'approved_providers': ServiceProviderProfile.objects.filter(verification_status='APPROVED').count(),
        'suspended_accounts': User.objects.filter(is_suspended=True).count(),
        'total_appointments': appointments.count(),
        'pending_appointments': appointments.filter(status='PENDING').count(),
        'completed_appointments': appointments.filter(status='COMPLETED').count(),
        'today_appointments': appointments.filter(date=today).count(),
        'monthly_appointments': appointments.filter(date__gte=month_start).count(),
        'total_categories': ServiceCategory.objects.count(),
    }
    recent_appointments = appointments.order_by('-created_at')[:10]
    pending_providers = provider_profiles.filter(
        verification_status='PENDING'
    )[:5]
    latest_users = User.objects.exclude(is_superuser=True).order_by('-date_joined')[:5]
    return render(request, 'admin/dashboard.html', {
        'stats': stats,
        'recent_appointments': recent_appointments,
        'pending_providers': pending_providers,
        'category_usage': category_usage,
        'latest_users': latest_users,
    })


@admin_required
def admin_users(request):
    """Admin view for managing users."""
    search = request.GET.get('search', '')
    role_filter = request.GET.get('role', '')
    status_filter = request.GET.get('status', '')
    users = User.objects.exclude(is_superuser=True)
    if search:
        users = users.filter(Q(username__icontains=search) | Q(email__icontains=search))
    if role_filter:
        users = users.filter(role=role_filter)
    if status_filter == 'active':
        users = users.filter(is_suspended=False)
    elif status_filter == 'suspended':
        users = users.filter(is_suspended=True)
    users = users.order_by('-date_joined')
    paginator = Paginator(users, 10)
    page = request.GET.get('page')
    users_page = paginator.get_page(page)
    return render(request, 'admin/users.html', {
        'users': users_page,
        'search': search,
        'role_filter': role_filter,
        'status_filter': status_filter,
        'user_counts': {
            'all': User.objects.exclude(is_superuser=True).count(),
            'active': User.objects.exclude(is_superuser=True).filter(is_suspended=False).count(),
            'suspended': User.objects.exclude(is_superuser=True).filter(is_suspended=True).count(),
        },
    })


@admin_required
def admin_user_detail(request, user_id):
    """Admin detail view for a specific user account."""
    managed_user = get_object_or_404(User, id=user_id)
    appointments_qs = Appointment.objects.filter(
        Q(user=managed_user) | Q(provider=managed_user)
    ).select_related('user', 'provider', 'service_category').order_by('-created_at')

    context = {
        'managed_user': managed_user,
        'appointments': appointments_qs[:8],
        'appointment_stats': {
            'total': appointments_qs.count(),
            'pending': appointments_qs.filter(status='PENDING').count(),
            'approved': appointments_qs.filter(status='APPROVED').count(),
            'completed': appointments_qs.filter(status='COMPLETED').count(),
            'cancelled': appointments_qs.filter(status='CANCELLED').count(),
        },
    }

    if managed_user.role == 'PROVIDER':
        profile = getattr(managed_user, 'provider_profile', None)
        context['provider_profile'] = profile
        context['availability_stats'] = {
            'total': AppointmentSlot.objects.filter(provider=managed_user).count(),
            'open': AppointmentSlot.objects.filter(provider=managed_user, is_booked=False).count(),
            'booked': AppointmentSlot.objects.filter(provider=managed_user, is_booked=True).count(),
        }

    return render(request, 'admin/user_detail.html', context)


@admin_required
def admin_suspend_user(request, user_id):
    """Toggle user suspension."""
    if request.method != 'POST':
        return redirect('accounts:admin_users')
    user = get_object_or_404(User, id=user_id)
    if user.is_superuser:
        messages.error(request, 'Cannot suspend superuser.')
        return redirect('accounts:admin_users')
    user.is_suspended = not user.is_suspended
    user.save()
    action = 'suspended' if user.is_suspended else 'unsuspended'
    messages.success(request, f'User {user.username} has been {action}.')
    next_url = request.POST.get('next')
    if next_url:
        return redirect(next_url)
    return redirect('accounts:admin_users')


@admin_required
def admin_providers(request):
    """Admin view for managing service providers."""
    search = request.GET.get('search', '')
    status_filter = request.GET.get('status', '')
    category_filter = request.GET.get('category', '')
    profiles = ServiceProviderProfile.objects.select_related('user', 'service_category')
    if search:
        profiles = profiles.filter(
            Q(user__username__icontains=search) | Q(user__email__icontains=search)
        )
    if status_filter:
        profiles = profiles.filter(verification_status=status_filter)
    if category_filter:
        profiles = profiles.filter(service_category_id=category_filter)
    profiles = profiles.order_by('-created_at')
    paginator = Paginator(profiles, 10)
    page = request.GET.get('page')
    providers_page = paginator.get_page(page)
    return render(request, 'admin/providers.html', {
        'providers': providers_page,
        'search': search,
        'status_filter': status_filter,
        'category_filter': category_filter,
        'categories': ServiceCategory.objects.filter(is_active=True),
        'provider_counts': {
            'all': ServiceProviderProfile.objects.count(),
            'pending': ServiceProviderProfile.objects.filter(verification_status='PENDING').count(),
            'approved': ServiceProviderProfile.objects.filter(verification_status='APPROVED').count(),
            'rejected': ServiceProviderProfile.objects.filter(verification_status='REJECTED').count(),
        },
    })


@admin_required
def admin_provider_detail(request, provider_id):
    """Admin detail view for a specific provider."""
    profile = get_object_or_404(
        ServiceProviderProfile.objects.select_related('user', 'service_category'),
        id=provider_id,
    )
    appointments_qs = Appointment.objects.filter(provider=profile.user).select_related(
        'user', 'service_category'
    ).order_by('-created_at')
    availability_qs = AppointmentSlot.objects.filter(provider=profile.user).order_by('date', 'start_time')
    return render(request, 'admin/provider_detail.html', {
        'profile': profile,
        'appointments': appointments_qs[:8],
        'availability': availability_qs[:8],
        'appointment_stats': {
            'total': appointments_qs.count(),
            'pending': appointments_qs.filter(status='PENDING').count(),
            'approved': appointments_qs.filter(status='APPROVED').count(),
            'completed': appointments_qs.filter(status='COMPLETED').count(),
            'cancelled': appointments_qs.filter(status='CANCELLED').count(),
        },
        'availability_stats': {
            'total': availability_qs.count(),
            'open': availability_qs.filter(is_booked=False).count(),
            'booked': availability_qs.filter(is_booked=True).count(),
        },
    })


@admin_required
def admin_verify_provider(request, provider_id):
    """Approve or reject a provider."""
    profile = get_object_or_404(ServiceProviderProfile, id=provider_id)
    action = request.POST.get('action')
    if action == 'approve':
        profile.verification_status = 'APPROVED'
        profile.user.is_verified = True
        profile.user.is_suspended = False
        profile.user.save()
        profile.save()
        messages.success(request, f'Provider {profile.user.username} has been approved.')
    elif action == 'reject':
        profile.verification_status = 'REJECTED'
        profile.user.is_verified = False
        profile.user.save()
        profile.save()
        messages.warning(request, f'Provider {profile.user.username} has been rejected.')
    else:
        messages.error(request, 'Invalid action.')

    next_url = request.POST.get('next')
    if next_url:
        return redirect(next_url)
    return redirect('accounts:admin_providers')


@admin_required
def admin_categories(request):
    """Admin: Manage service categories."""
    categories = ServiceCategory.objects.annotate(
        provider_count=Count('providers', distinct=True),
        appointment_count=Count('appointments', distinct=True),
    )
    return render(request, 'admin/categories.html', {
        'categories': categories,
        'category_stats': {
            'total': categories.count(),
            'active': categories.filter(is_active=True).count(),
            'inactive': categories.filter(is_active=False).count(),
        },
    })


@admin_required
def admin_category_create(request):
    """Admin: Create service category."""
    if request.method == 'POST':
        form = ServiceCategoryForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Category created successfully!')
            return redirect('accounts:admin_categories')
    else:
        form = ServiceCategoryForm()
    return render(request, 'admin/category_form.html', {'form': form, 'action': 'Create'})


@admin_required
def admin_category_edit(request, category_id):
    """Admin: Edit service category."""
    category = get_object_or_404(ServiceCategory, id=category_id)
    if request.method == 'POST':
        form = ServiceCategoryForm(request.POST, instance=category)
        if form.is_valid():
            form.save()
            messages.success(request, 'Category updated successfully!')
            return redirect('accounts:admin_categories')
    else:
        form = ServiceCategoryForm(instance=category)
    return render(request, 'admin/category_form.html', {'form': form, 'action': 'Edit', 'category': category})


@admin_required
def admin_category_delete(request, category_id):
    """Admin: Delete service category."""
    category = get_object_or_404(ServiceCategory, id=category_id)
    if request.method == 'POST':
        category.delete()
        messages.success(request, 'Category deleted successfully!')
        return redirect('accounts:admin_categories')
    return render(request, 'admin/category_confirm_delete.html', {'category': category})


@admin_required
def admin_all_appointments(request):
    """Admin view for all appointments."""
    status_filter = request.GET.get('status', '')
    category_filter = request.GET.get('category', '')
    search = request.GET.get('search', '')

    appointments = Appointment.objects.select_related(
        'user', 'provider', 'service_category'
    ).order_by('-created_at')
    if status_filter:
        appointments = appointments.filter(status=status_filter)
    if category_filter:
        appointments = appointments.filter(service_category_id=category_filter)
    if search:
        appointments = appointments.filter(
            Q(user__username__icontains=search) |
            Q(provider__username__icontains=search) |
            Q(service_category__name__icontains=search)
        )
    paginator = Paginator(appointments, 10)
    page = request.GET.get('page')
    appointments_page = paginator.get_page(page)
    return render(request, 'admin/appointments.html', {
        'appointments': appointments_page,
        'status_filter': status_filter,
        'category_filter': category_filter,
        'search': search,
        'categories': ServiceCategory.objects.filter(is_active=True),
        'appointment_counts': {
            'all': Appointment.objects.count(),
            'pending': Appointment.objects.filter(status='PENDING').count(),
            'approved': Appointment.objects.filter(status='APPROVED').count(),
            'completed': Appointment.objects.filter(status='COMPLETED').count(),
            'cancelled': Appointment.objects.filter(status='CANCELLED').count(),
        },
    })


@admin_required
def admin_appointment_detail(request, appointment_id):
    """Admin detail view for a specific appointment."""
    appointment = get_object_or_404(
        Appointment.objects.select_related('user', 'provider', 'service_category', 'slot', 'availability'),
        id=appointment_id,
    )
    return render(request, 'admin/appointment_detail.html', {'appointment': appointment})


@admin_required
def admin_update_appointment(request, appointment_id):
    """Admin can update appointment status when intervention is needed."""
    appointment = get_object_or_404(Appointment.objects.select_related('slot', 'availability'), id=appointment_id)
    if request.method == 'POST':
        new_status = request.POST.get('status')
        valid_statuses = {'PENDING', 'APPROVED', 'REJECTED', 'COMPLETED', 'CANCELLED'}
        if new_status in valid_statuses:
            appointment.status = new_status
            appointment.save()
            if appointment.slot:
                appointment.slot.is_booked = new_status not in {'REJECTED', 'CANCELLED'}
                appointment.slot.save()
            elif appointment.availability:
                appointment.availability.is_booked = new_status not in {'REJECTED', 'CANCELLED'}
                appointment.availability.save()
            messages.success(request, f'Appointment updated to {new_status}.')
        else:
            messages.error(request, 'Invalid appointment status.')

    next_url = request.POST.get('next')
    if next_url:
        return redirect(next_url)
    return redirect('accounts:admin_all_appointments')
