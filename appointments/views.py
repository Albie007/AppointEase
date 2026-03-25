"""
Views for provider schedules, slot generation, and appointment booking.
"""
import datetime

from django.contrib import messages
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from accounts.decorators import provider_required, user_required
from accounts.models import ServiceProviderProfile
from services.models import ServiceCategory

from .forms import BookAppointmentForm, ProviderScheduleForm, SlotDateForm
from .models import Appointment, AppointmentSlot, ProviderSchedule
from .utils import book_slot_for_user, get_available_slots, generate_slots_for_date, get_provider_schedule, release_slot_if_needed, reset_future_open_slots
from services.models import Service


@provider_required
def manage_availability(request):
    """Provider: configure weekly schedule and preview generated slots."""
    schedule, _ = ProviderSchedule.objects.get_or_create(
        provider=request.user,
        defaults={
            'working_days': [0, 1, 2, 3, 4],
            'start_time': datetime.time(hour=9),
            'end_time': datetime.time(hour=17),
            'slot_duration': 30,
            'max_appointments_per_day': 20,
        },
    )

    if request.method == 'POST':
        form = ProviderScheduleForm(request.POST, instance=schedule)
        if form.is_valid():
            schedule = form.save()
            reset_future_open_slots(request.user)
            messages.success(request, 'Schedule updated. Slots will be generated automatically when users view dates.')
            return redirect('appointments:manage_availability')
    else:
        form = ProviderScheduleForm(instance=schedule)

    today = timezone.localdate()
    preview_days = []
    for offset in range(7):
        target_date = today + datetime.timedelta(days=offset)
        slots = generate_slots_for_date(request.user, target_date)
        if schedule.works_on(target_date):
            preview_days.append({
                'date': target_date,
                'slots': list(slots[:6]),
                'count': slots.count(),
            })

    slots = AppointmentSlot.objects.filter(provider=request.user).order_by('date', 'start_time')
    paginator = Paginator(slots, 12)
    page = request.GET.get('page')
    slots_page = paginator.get_page(page)

    return render(request, 'provider/availability.html', {
        'form': form,
        'schedule': schedule,
        'preview_days': preview_days,
        'slots': slots_page,
    })


@provider_required
def add_availability(request):
    return redirect('appointments:manage_availability')


@provider_required
def edit_availability(request, slot_id):
    return redirect('appointments:manage_availability')


@provider_required
def delete_availability(request, slot_id):
    return redirect('appointments:manage_availability')


@provider_required
def provider_appointments(request):
    """Provider: view and manage appointment requests."""
    status_filter = request.GET.get('status', '')
    appointments = Appointment.objects.filter(provider=request.user).select_related('user', 'service_category', 'service', 'slot')
    if status_filter:
        appointments = appointments.filter(status=status_filter)
    paginator = Paginator(appointments, 10)
    page = request.GET.get('page')
    appointments_page = paginator.get_page(page)
    return render(request, 'provider/appointments.html', {
        'appointments': appointments_page,
        'status_filter': status_filter,
    })


@provider_required
def update_appointment_status(request, appointment_id):
    """Provider: approve/reject/complete/cancel an appointment."""
    appointment = get_object_or_404(Appointment, id=appointment_id, provider=request.user)
    if request.method == 'POST':
        new_status = request.POST.get('status')
        valid_statuses = ['APPROVED', 'REJECTED', 'COMPLETED', 'CANCELLED']
        if new_status in valid_statuses:
            appointment.status = new_status
            appointment.save(update_fields=['status', 'updated_at'])
            if new_status in ('REJECTED', 'CANCELLED'):
                release_slot_if_needed(appointment)
            messages.success(request, f'Appointment status updated to {new_status}.')
        else:
            messages.error(request, 'Invalid status.')
    return redirect('appointments:provider_appointments')


@user_required
def browse_providers(request):
    """User: browse verified providers, optionally filtered by category."""
    category_id = request.GET.get('category', '')
    search = request.GET.get('search', '')
    categories = ServiceCategory.objects.filter(is_active=True)
    providers = ServiceProviderProfile.objects.filter(
        verification_status='APPROVED',
        user__is_suspended=False,
    ).select_related('user', 'service_category').distinct()

    if category_id:
        providers = providers.filter(service_category_id=category_id)
    if search:
        providers = providers.filter(user__username__icontains=search)

    paginator = Paginator(providers, 9)
    page = request.GET.get('page')
    providers_page = paginator.get_page(page)

    return render(request, 'user/browse_providers.html', {
        'providers': providers_page,
        'categories': categories,
        'selected_category': int(category_id) if category_id else None,
        'search': search,
    })


@user_required
def provider_detail(request, provider_id):
    """User: view provider profile and date-based generated slots."""
    profile = get_object_or_404(
        ServiceProviderProfile.objects.select_related('user', 'service_category', 'user__schedule'),
        user_id=provider_id,
        verification_status='APPROVED',
        user__is_suspended=False,
    )
    schedule = get_provider_schedule(profile.user)
    services = Service.objects.filter(provider=profile.user).select_related('category').order_by('service_name')
    selected_service_id = request.GET.get('service', '')
    selected_service = None
    if selected_service_id:
        selected_service = services.filter(id=selected_service_id).first()

    if not schedule or not schedule.is_active:
        messages.warning(request, 'This provider has not configured availability yet.')
        return redirect('appointments:browse_providers')

    selected_date = timezone.localdate()
    if 'date' in request.GET:
        date_form = SlotDateForm(request.GET)
        if date_form.is_valid():
            selected_date = date_form.cleaned_data['date']
        else:
            messages.error(request, date_form.errors.get('date', ['Invalid date selected.'])[0])
    else:
        date_form = SlotDateForm(initial={'date': selected_date})

    generated_slots = generate_slots_for_date(profile.user, selected_date)
    available_slots = get_available_slots(profile.user, selected_date)

    return render(request, 'user/provider_detail.html', {
        'profile': profile,
        'schedule': schedule,
        'date_form': date_form,
        'selected_date': selected_date,
        'available_slots': available_slots,
        'generated_slot_count': generated_slots.count(),
        'is_working_day': schedule.works_on(selected_date),
        'services': services,
        'selected_service': selected_service,
    })


@user_required
def book_appointment(request, slot_id):
    """User: book a generated appointment slot."""
    slot = get_object_or_404(
        AppointmentSlot.objects.select_related('provider__provider_profile'),
        id=slot_id,
    )
    if slot.date < timezone.localdate() or slot.is_past:
        messages.error(request, 'Cannot book past slots.')
        return redirect('appointments:provider_detail', provider_id=slot.provider_id)

    if request.method == 'POST':
        form = BookAppointmentForm(request.POST)
        if form.is_valid():
            service = get_object_or_404(Service, id=request.POST.get('service_id'), provider=slot.provider)
            try:
                book_slot_for_user(slot_id=slot.id, user=request.user, service=service, notes=form.cleaned_data.get('notes', ''))
            except ValueError as exc:
                messages.error(request, str(exc))
                return redirect('appointments:provider_detail', provider_id=slot.provider_id)
            messages.success(request, 'Appointment booked successfully! Waiting for provider approval.')
            return redirect('appointments:my_appointments')
    else:
        form = BookAppointmentForm()

    selected_service = None
    service_id = request.GET.get('service')
    if service_id:
        selected_service = get_object_or_404(Service, id=service_id, provider=slot.provider)
    elif slot.provider.services.exists():
        selected_service = slot.provider.services.first()
    if selected_service is None:
        messages.error(request, 'This provider has no bookable services yet.')
        return redirect('appointments:provider_detail', provider_id=slot.provider.id)

    return render(request, 'user/book_appointment.html', {'slot': slot, 'form': form, 'selected_service': selected_service})


@user_required
def my_appointments(request):
    """User: view all personal appointments."""
    status_filter = request.GET.get('status', '')
    appointments = Appointment.objects.filter(user=request.user).select_related('provider', 'service_category', 'service', 'slot')
    if status_filter:
        appointments = appointments.filter(status=status_filter)
    paginator = Paginator(appointments, 10)
    page = request.GET.get('page')
    appointments_page = paginator.get_page(page)
    return render(request, 'user/appointments.html', {
        'appointments': appointments_page,
        'status_filter': status_filter,
    })


@user_required
def cancel_appointment(request, appointment_id):
    """User: cancel an appointment before the scheduled time."""
    appointment = get_object_or_404(Appointment, id=appointment_id, user=request.user)
    if not appointment.can_cancel:
        messages.error(request, 'This appointment cannot be cancelled.')
        return redirect('appointments:my_appointments')
    if request.method == 'POST':
        appointment.status = 'CANCELLED'
        appointment.save(update_fields=['status', 'updated_at'])
        release_slot_if_needed(appointment)
        messages.success(request, 'Appointment cancelled successfully.')
        return redirect('appointments:my_appointments')
    return render(request, 'user/cancel_appointment.html', {'appointment': appointment})
