"""
Service category and provider service models.
"""
from django.core.validators import MinValueValidator
from django.db import models


class ServiceCategory(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField()
    icon = models.CharField(max_length=50, default='fas fa-briefcase', help_text='FontAwesome icon class')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Service Category'
        verbose_name_plural = 'Service Categories'
        ordering = ['name']

    def __str__(self):
        return self.name


class Service(models.Model):
    provider = models.ForeignKey(
        'accounts.CustomUser',
        on_delete=models.CASCADE,
        related_name='services',
        limit_choices_to={'role': 'PROVIDER'},
    )
    service_name = models.CharField(max_length=150)
    category = models.ForeignKey(
        ServiceCategory,
        on_delete=models.CASCADE,
        related_name='services',
    )
    description = models.TextField()
    price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, validators=[MinValueValidator(0)])
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['service_name']
        constraints = [
            models.UniqueConstraint(fields=['provider', 'service_name'], name='unique_provider_service_name'),
        ]

    def __str__(self):
        return f"{self.service_name} - {self.provider.username}"
