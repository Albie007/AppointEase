from datetime import date, time, timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from accounts.models import ServiceProviderProfile
from services.models import Service, ServiceCategory

from .models import Appointment, AppointmentSlot, ProviderSchedule
from .utils import book_slot_for_user, generate_slots_for_date, get_available_slots

User = get_user_model()


class ProviderScheduleTests(TestCase):
    def setUp(self):
        self.provider = User.objects.create_user(username='provider', password='testpass123', role='PROVIDER')
        self.user = User.objects.create_user(username='user', password='testpass123', role='USER')
        self.category = ServiceCategory.objects.create(name='Wellness', description='Wellness services')
        ServiceProviderProfile.objects.create(
            user=self.provider,
            phone='9999999999',
            address='Address',
            qualification='Certified',
            experience=3,
            service_category=self.category,
            verification_status='APPROVED',
        )
        self.service = Service.objects.create(
            provider=self.provider,
            service_name='Wellness Session',
            category=self.category,
            description='Relaxation service',
            price=50,
        )
        self.target_date = date.today() + timedelta(days=(7 - date.today().weekday()) % 7)
        ProviderSchedule.objects.create(
            provider=self.provider,
            working_days=[self.target_date.weekday()],
            start_time=time(9, 0),
            end_time=time(12, 0),
            slot_duration=30,
            max_appointments_per_day=4,
        )

    def test_slots_are_generated_from_schedule_and_limited_by_daily_limit(self):
        slots = generate_slots_for_date(self.provider, self.target_date)
        self.assertEqual(slots.count(), 4)
        self.assertEqual(slots.first().start_time, time(9, 0))
        self.assertEqual(slots.last().end_time, time(11, 0))

    def test_booking_marks_slot_booked_and_blocks_repeat_booking(self):
        slot = generate_slots_for_date(self.provider, self.target_date).first()
        appointment = book_slot_for_user(slot_id=slot.id, user=self.user, service=self.service, notes='Test note')
        slot.refresh_from_db()
        self.assertEqual(appointment.slot_id, slot.id)
        self.assertTrue(slot.is_booked)
        with self.assertRaisesMessage(ValueError, 'This slot has already been booked.'):
            book_slot_for_user(slot_id=slot.id, user=self.user, service=self.service)

    def test_daily_limit_stops_additional_bookings(self):
        slots = list(generate_slots_for_date(self.provider, self.target_date))
        for index, slot in enumerate(slots):
            booking_user = User.objects.create_user(username=f'user{index}', password='testpass123', role='USER')
            book_slot_for_user(slot_id=slot.id, user=booking_user, service=self.service)

        extra_slot = AppointmentSlot.objects.create(
            provider=self.provider,
            date=self.target_date,
            start_time=time(13, 0),
            end_time=time(13, 30),
            is_booked=False,
        )
        with self.assertRaisesMessage(ValueError, 'Daily appointment limit reached for this provider.'):
            book_slot_for_user(slot_id=extra_slot.id, user=self.user, service=self.service)


class UserBookingFlowTests(TestCase):
    def setUp(self):
        self.provider = User.objects.create_user(username='provider', password='testpass123', role='PROVIDER')
        self.user = User.objects.create_user(username='user', password='testpass123', role='USER')
        self.category = ServiceCategory.objects.create(name='Salon', description='Beauty services')
        ServiceProviderProfile.objects.create(
            user=self.provider,
            phone='1234567890',
            address='Address',
            qualification='Stylist',
            experience=5,
            service_category=self.category,
            verification_status='APPROVED',
        )
        self.service = Service.objects.create(
            provider=self.provider,
            service_name='Haircut',
            category=self.category,
            description='Hair styling service',
            price=20,
        )
        self.target_date = date.today() + timedelta(days=1)
        ProviderSchedule.objects.create(
            provider=self.provider,
            working_days=[self.target_date.weekday()],
            start_time=time(9, 0),
            end_time=time(10, 0),
            slot_duration=30,
            max_appointments_per_day=2,
        )
        self.client.force_login(self.user)

    def test_provider_detail_renders_generated_slots(self):
        response = self.client.get(reverse('appointments:provider_detail', args=[self.provider.id]), {'date': self.target_date.isoformat(), 'service': self.service.id})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Available Slots')

    def test_cancelling_appointment_reopens_slot(self):
        slot = generate_slots_for_date(self.provider, self.target_date).first()
        appointment = book_slot_for_user(slot_id=slot.id, user=self.user, service=self.service)
        response = self.client.post(reverse('appointments:cancel_appointment', args=[appointment.id]))
        self.assertRedirects(response, reverse('appointments:my_appointments'))
        appointment.refresh_from_db()
        slot.refresh_from_db()
        self.assertEqual(appointment.status, 'CANCELLED')
        self.assertFalse(slot.is_booked)
