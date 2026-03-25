from datetime import date, time

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from accounts.models import ServiceProviderProfile
from appointments.models import Appointment, AppointmentSlot, ProviderSchedule
from services.models import Service, ServiceCategory

User = get_user_model()


class AdminDashboardTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username='admin',
            password='testpass123',
            role='ADMIN',
            email='admin@example.com',
        )
        self.user = User.objects.create_user(
            username='customer',
            password='testpass123',
            role='USER',
            email='customer@example.com',
        )
        self.provider_user = User.objects.create_user(
            username='provider',
            password='testpass123',
            role='PROVIDER',
            email='provider@example.com',
        )
        self.category = ServiceCategory.objects.create(
            name='Consultation',
            description='General consultation services',
            icon='fas fa-stethoscope',
        )
        self.provider_profile = ServiceProviderProfile.objects.create(
            user=self.provider_user,
            phone='9999999999',
            address='Provider address',
            qualification='MBBS',
            experience=5,
            about='Experienced provider',
            verification_status='PENDING',
            service_category=self.category,
        )
        self.schedule = ProviderSchedule.objects.create(
            provider=self.provider_user,
            working_days=[date.today().weekday()],
            start_time=time(9, 0),
            end_time=time(17, 0),
            slot_duration=30,
            max_appointments_per_day=20,
        )
        self.slot = AppointmentSlot.objects.create(
            provider=self.provider_user,
            date=date.today(),
            start_time=time(10, 0),
            end_time=time(10, 30),
            is_booked=True,
        )
        self.service = Service.objects.create(
            provider=self.provider_user,
            service_name='Consultation',
            category=self.category,
            description='General consultation service',
            price=100,
        )
        self.appointment = Appointment.objects.create(
            user=self.user,
            provider=self.provider_user,
            service=self.service,
            service_category=self.category,
            slot=self.slot,
            date=date.today(),
            time_slot='10:00 - 10:30',
            status='PENDING',
            notes='Initial booking',
        )
        self.client.force_login(self.admin)

    def test_admin_pages_render(self):
        urls = [
            reverse('accounts:admin_dashboard'),
            reverse('accounts:admin_users'),
            reverse('accounts:admin_user_detail', args=[self.user.id]),
            reverse('accounts:admin_providers'),
            reverse('accounts:admin_provider_detail', args=[self.provider_profile.id]),
            reverse('accounts:admin_categories'),
            reverse('accounts:admin_all_appointments'),
            reverse('accounts:admin_appointment_detail', args=[self.appointment.id]),
        ]

        for url in urls:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)

    def test_admin_can_approve_provider(self):
        response = self.client.post(
            reverse('accounts:admin_verify_provider', args=[self.provider_profile.id]),
            {'action': 'approve'},
        )
        self.assertRedirects(response, reverse('accounts:admin_providers'))
        self.provider_profile.refresh_from_db()
        self.provider_user.refresh_from_db()
        self.assertEqual(self.provider_profile.verification_status, 'APPROVED')
        self.assertTrue(self.provider_user.is_verified)

    def test_admin_can_update_appointment_status(self):
        response = self.client.post(
            reverse('accounts:admin_update_appointment', args=[self.appointment.id]),
            {'status': 'CANCELLED'},
        )
        self.assertRedirects(response, reverse('accounts:admin_all_appointments'))
        self.appointment.refresh_from_db()
        self.slot.refresh_from_db()
        self.assertEqual(self.appointment.status, 'CANCELLED')
        self.assertFalse(self.slot.is_booked)

    def test_django_admin_url_redirects_to_custom_admin_dashboard_for_admin(self):
        response = self.client.get('/django-admin/')
        self.assertRedirects(response, reverse('accounts:admin_dashboard'))


class AdminEntrypointAnonymousTests(TestCase):
    def test_django_admin_url_redirects_to_login_for_anonymous_user(self):
        response = self.client.get('/django-admin/')
        self.assertRedirects(response, reverse('accounts:login'))

    def test_django_admin_nested_paths_also_redirect_to_login(self):
        response = self.client.get('/django-admin/login/?next=/django-admin/')
        self.assertRedirects(response, reverse('accounts:login'))


class ProviderLoginTests(TestCase):
    def setUp(self):
        self.provider = User.objects.create_user(
            username='provider_login',
            password='testpass123',
            role='PROVIDER',
            email='provider@login.com',
        )
        category = ServiceCategory.objects.create(name='Health', description='Health category')
        ServiceProviderProfile.objects.create(
            user=self.provider,
            phone='1234567890',
            address='Address',
            qualification='Doctor',
            experience=2,
            verification_status='PENDING',
            service_category=category,
        )
        self.user = User.objects.create_user(
            username='normal_user',
            password='testpass123',
            role='USER',
            email='user@login.com',
        )

    def test_provider_login_route_allows_provider_and_redirects_to_pending(self):
        response = self.client.post(reverse('accounts:provider_login'), {
            'username': 'provider_login',
            'password': 'testpass123',
        })
        self.assertRedirects(response, reverse('accounts:provider_pending'))

    def test_provider_login_route_rejects_non_provider(self):
        response = self.client.post(reverse('accounts:provider_login'), {
            'username': 'normal_user',
            'password': 'testpass123',
        }, follow=True)
        self.assertContains(response, 'This login page is only for service providers.')

    def test_general_login_route_rejects_provider(self):
        response = self.client.post(reverse('accounts:login'), {
            'username': 'provider_login',
            'password': 'testpass123',
        }, follow=True)
        self.assertContains(response, 'Providers must sign in through the Provider Login page.')
        self.assertEqual(int(self.client.session.get('_auth_user_id', 0)), 0)


class RegistrationSeparationTests(TestCase):
    def test_general_register_always_creates_user_role(self):
        response = self.client.post(reverse('accounts:register'), {
            'username': 'new_provider_attempt',
            'email': 'attempt@example.com',
            'phone': '9876543210',
            'password1': 'Strongpass123!',
            'password2': 'Strongpass123!',
            'role': 'PROVIDER',
        })

        self.assertRedirects(response, reverse('accounts:user_dashboard'))
        created_user = User.objects.get(username='new_provider_attempt')
        self.assertEqual(created_user.role, 'USER')
        self.assertFalse(ServiceProviderProfile.objects.filter(user=created_user).exists())


class SessionSecurityTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='secure_user',
            password='testpass123',
            role='USER',
            email='secure_user@example.com',
        )
        self.admin = User.objects.create_user(
            username='secure_admin',
            password='testpass123',
            role='ADMIN',
            email='secure_admin@example.com',
        )
        self.provider = User.objects.create_user(
            username='secure_provider',
            password='testpass123',
            role='PROVIDER',
            email='secure_provider@example.com',
        )
        category = ServiceCategory.objects.create(name='Secure Health', description='Secure category')
        ServiceProviderProfile.objects.create(
            user=self.provider,
            phone='1234567890',
            address='Secure Address',
            qualification='Doctor',
            experience=3,
            verification_status='APPROVED',
            service_category=category,
        )

    def test_protected_pages_set_no_cache_headers(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse('accounts:user_dashboard'))
        cache_control = response.get('Cache-Control', '')
        self.assertIn('no-store', cache_control)
        self.assertIn('no-cache', cache_control)
        self.assertEqual(response.get('Pragma'), 'no-cache')
        self.assertEqual(response.get('Expires'), '0')

    def test_logout_blocks_access_to_protected_page(self):
        self.client.force_login(self.user)
        self.client.get(reverse('accounts:user_dashboard'))
        self.client.get(reverse('accounts:logout'))

        response = self.client.get(reverse('accounts:user_dashboard'))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('accounts:login'), response.url)

    def test_wrong_role_dashboard_access_redirects_to_own_dashboard(self):
        self.client.force_login(self.provider)
        response = self.client.get(reverse('accounts:user_dashboard'))
        self.assertRedirects(response, reverse('accounts:provider_dashboard'))

        self.client.force_login(self.admin)
        response = self.client.get(reverse('accounts:user_dashboard'))
        self.assertRedirects(response, reverse('accounts:admin_dashboard'))
