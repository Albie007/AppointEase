"""
Custom User Model and Service Provider Profile.
"""
from django.contrib.auth.models import AbstractUser
from django.db import models


class CustomUser(AbstractUser):
    ROLE_CHOICES = (
        ('ADMIN', 'Admin'),
        ('PROVIDER', 'Service Provider'),
        ('USER', 'User'),
    )
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='USER')
    phone = models.CharField(max_length=15, blank=True, null=True)
    is_verified = models.BooleanField(default=False)  # for providers
    is_suspended = models.BooleanField(default=False)
    profile_picture = models.ImageField(upload_to='profile_pics/', blank=True, null=True)

    def __str__(self):
        return f"{self.username} ({self.role})"

    @property
    def is_admin(self):
        return self.role == 'ADMIN'

    @property
    def is_provider(self):
        return self.role == 'PROVIDER'

    @property
    def is_user(self):
        return self.role == 'USER'


class ServiceProviderProfile(models.Model):
    VERIFICATION_STATUS = (
        ('PENDING', 'Pending'),
        ('APPROVED', 'Approved'),
        ('REJECTED', 'Rejected'),
    )
    user = models.OneToOneField(CustomUser, on_delete=models.CASCADE, related_name='provider_profile')
    phone = models.CharField(max_length=15)
    address = models.TextField()
    qualification = models.CharField(max_length=200)
    experience = models.PositiveIntegerField(help_text='Years of experience')
    about = models.TextField(blank=True)
    verification_status = models.CharField(max_length=10, choices=VERIFICATION_STATUS, default='PENDING')
    service_category = models.ForeignKey(
        'services.ServiceCategory',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='providers'
    )
    profile_image = models.ImageField(upload_to='provider_pics/', blank=True, null=True)
    verification_document = models.FileField(upload_to='provider_docs/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Profile of {self.user.username}"

    @property
    def is_approved(self):
        return self.verification_status == 'APPROVED'
