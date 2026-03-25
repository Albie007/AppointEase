from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from accounts.models import ServiceProviderProfile

from .models import Service, ServiceCategory

User = get_user_model()


class ProviderServiceCrudTests(TestCase):
    def setUp(self):
        self.provider = User.objects.create_user(username='provider', password='testpass123', role='PROVIDER')
        self.category = ServiceCategory.objects.create(name='Tech Support', description='Technical help')
        ServiceProviderProfile.objects.create(
            user=self.provider,
            phone='1234567890',
            address='Address',
            qualification='Engineer',
            experience=4,
            service_category=self.category,
            verification_status='APPROVED',
        )
        self.client.force_login(self.provider)

    def test_provider_can_create_edit_and_delete_service(self):
        create_response = self.client.post(reverse('services:provider_service_create'), {
            'service_name': 'Laptop Repair',
            'category': self.category.id,
            'description': 'Repair and diagnostics',
            'price': '99.99',
        })
        self.assertRedirects(create_response, reverse('services:provider_service_list'))
        service = Service.objects.get(service_name='Laptop Repair')

        edit_response = self.client.post(reverse('services:provider_service_edit', args=[service.id]), {
            'service_name': 'Laptop Repair Pro',
            'category': self.category.id,
            'description': 'Repair and diagnostics',
            'price': '149.99',
        })
        self.assertRedirects(edit_response, reverse('services:provider_service_list'))
        service.refresh_from_db()
        self.assertEqual(service.service_name, 'Laptop Repair Pro')

        delete_response = self.client.post(reverse('services:provider_service_delete', args=[service.id]))
        self.assertRedirects(delete_response, reverse('services:provider_service_list'))
        self.assertFalse(Service.objects.filter(id=service.id).exists())
