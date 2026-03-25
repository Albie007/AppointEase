"""
Quick setup script: Creates admin user and sample service categories.
Run: python setup_initial_data.py
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'appointment_system.settings')
django.setup()

from accounts.models import CustomUser
from services.models import ServiceCategory

# Create admin user
if not CustomUser.objects.filter(username='admin').exists():
    admin = CustomUser.objects.create_superuser(
        username='admin',
        email='admin@appointease.com',
        password='Admin@1234',
        role='ADMIN'
    )
    print("✓ Admin user created: username=admin, password=Admin@1234")
else:
    print("⚠ Admin user already exists.")

# Sample service categories
categories = [
    {'name': 'Medical Consultation', 'description': 'General physician and specialist consultations', 'icon': 'fas fa-stethoscope'},
    {'name': 'Dental Care', 'description': 'Dental checkups, cleaning, and treatments', 'icon': 'fas fa-tooth'},
    {'name': 'Legal Advisory', 'description': 'Legal consultation and advisory services', 'icon': 'fas fa-balance-scale'},
    {'name': 'Fitness & Wellness', 'description': 'Personal training and wellness coaching', 'icon': 'fas fa-dumbbell'},
    {'name': 'Beauty & Salon', 'description': 'Hair, skin, and beauty services', 'icon': 'fas fa-spa'},
    {'name': 'Home Services', 'description': 'Plumbing, electrical, and repair services', 'icon': 'fas fa-tools'},
]

for cat_data in categories:
    cat, created = ServiceCategory.objects.get_or_create(
        name=cat_data['name'],
        defaults={'description': cat_data['description'], 'icon': cat_data['icon']}
    )
    status = "✓ Created" if created else "⚠ Already exists"
    print(f"{status}: {cat.name}")

print("\n✅ Setup complete! Run: python manage.py runserver")
print("   Admin login: http://127.0.0.1:8000/accounts/login/")
print("   Username: admin | Password: Admin@1234")
