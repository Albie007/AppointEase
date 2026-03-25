"""
Scheduling and booking helpers.
"""
import datetime

from django.core.cache import cache
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from .models import Appointment, AppointmentSlot, ProviderSchedule


ACTIVE_APPOINTMENT_STATUSES = ('PENDING', 'APPROVED', 'COMPLETED')


def _slot_cache_key(provider_id, target_date):
    return f"provider_slots_generated:{provider_id}:{target_date.isoformat()}"


def get_provider_schedule(provider):
    return getattr(provider, 'schedule', None)


def generate_slots_for_date(provider, target_date):
    schedule = get_provider_schedule(provider)
    if not schedule or not schedule.works_on(target_date):
        return AppointmentSlot.objects.none()

    if target_date < timezone.localdate():
        return AppointmentSlot.objects.none()

    cache_key = _slot_cache_key(provider.id, target_date)
    if cache.get(cache_key):
        return AppointmentSlot.objects.filter(provider=provider, date=target_date).order_by('start_time')

    start_dt = datetime.datetime.combine(target_date, schedule.start_time)
    end_dt = datetime.datetime.combine(target_date, schedule.end_time)
    duration = datetime.timedelta(minutes=schedule.slot_duration)

    slots_to_create = []
    current = start_dt
    created_count = 0
    while current + duration <= end_dt and created_count < schedule.max_appointments_per_day:
        slot_start = current.time()
        slot_end = (current + duration).time()
        slots_to_create.append(
            AppointmentSlot(
                provider=provider,
                date=target_date,
                start_time=slot_start,
                end_time=slot_end,
            )
        )
        current += duration
        created_count += 1

    if slots_to_create:
        AppointmentSlot.objects.bulk_create(slots_to_create, ignore_conflicts=True)

    cache.set(cache_key, True, timeout=60 * 15)
    return AppointmentSlot.objects.filter(provider=provider, date=target_date).order_by('start_time')


def get_available_slots(provider, target_date):
    generate_slots_for_date(provider, target_date)
    queryset = AppointmentSlot.objects.filter(
        provider=provider,
        date=target_date,
        is_booked=False,
    ).order_by('start_time')
    if target_date == timezone.localdate():
        queryset = queryset.filter(start_time__gt=timezone.localtime().time())
    return queryset


def reset_future_open_slots(provider):
    today = timezone.localdate()
    AppointmentSlot.objects.filter(
        provider=provider,
        date__gte=today,
        is_booked=False,
    ).delete()

    for offset in range(60):
        cache.delete(_slot_cache_key(provider.id, today + datetime.timedelta(days=offset)))


def get_daily_appointment_count(provider, target_date):
    return Appointment.objects.filter(
        provider=provider,
        date=target_date,
    ).exclude(status__in=('REJECTED', 'CANCELLED')).count()


@transaction.atomic
def book_slot_for_user(*, slot_id, user, service=None, notes=''):
    slot = AppointmentSlot.objects.select_for_update().select_related('provider__provider_profile').get(id=slot_id)
    provider = slot.provider
    schedule = get_provider_schedule(provider)

    if not schedule or not schedule.works_on(slot.date):
        raise ValueError('This provider is not available on the selected date.')
    if slot.is_booked:
        raise ValueError('This slot has already been booked.')
    if slot.is_past:
        raise ValueError('Past time slots cannot be booked.')
    if get_daily_appointment_count(provider, slot.date) >= schedule.max_appointments_per_day:
        raise ValueError('Daily appointment limit reached for this provider.')

    if service is None:
        raise ValueError('Select a service before booking.')
    if service.provider_id != provider.id:
        raise ValueError('Selected service does not belong to this provider.')

    appointment = Appointment.objects.create(
        user=user,
        provider=provider,
        service=service,
        service_category=provider.provider_profile.service_category,
        slot=slot,
        date=slot.date,
        time_slot=f"{slot.start_time.strftime('%H:%M')} - {slot.end_time.strftime('%H:%M')}",
        notes=notes,
        status='PENDING',
    )
    slot.is_booked = True
    slot.save(update_fields=['is_booked'])
    cache.delete(_slot_cache_key(provider.id, slot.date))
    return appointment


def release_slot_if_needed(appointment):
    slot = appointment.slot
    if slot:
        slot.is_booked = False
        slot.save(update_fields=['is_booked'])
        cache.delete(_slot_cache_key(slot.provider_id, slot.date))
