"""
Scheduling, slot, and appointment models.
"""
import datetime

from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


WEEKDAY_CHOICES = (
    (0, 'Monday'),
    (1, 'Tuesday'),
    (2, 'Wednesday'),
    (3, 'Thursday'),
    (4, 'Friday'),
    (5, 'Saturday'),
    (6, 'Sunday'),
)


class Availability(models.Model):
    """Legacy manual availability model kept for compatibility with old data."""

    provider = models.ForeignKey(
        'accounts.CustomUser',
        on_delete=models.CASCADE,
        related_name='availability_slots',
        limit_choices_to={'role': 'PROVIDER'},
    )
    date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    is_booked = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['date', 'start_time']
        unique_together = ('provider', 'date', 'start_time')

    def __str__(self):
        return f"{self.provider.username} | {self.date} | {self.start_time} - {self.end_time}"


class ProviderSchedule(models.Model):
    provider = models.OneToOneField(
        'accounts.CustomUser',
        on_delete=models.CASCADE,
        related_name='schedule',
        limit_choices_to={'role': 'PROVIDER'},
    )
    working_days = models.JSONField(default=list)
    start_time = models.TimeField()
    end_time = models.TimeField()
    slot_duration = models.PositiveSmallIntegerField(default=30)
    max_appointments_per_day = models.PositiveSmallIntegerField(default=20)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['provider__username']

    def __str__(self):
        return f"Schedule for {self.provider.username}"

    def clean(self):
        if self.end_time and self.start_time and self.end_time <= self.start_time:
            raise ValidationError({'end_time': 'End time must be greater than start time.'})

        if self.start_time and self.end_time:
            start_dt = datetime.datetime.combine(datetime.date.today(), self.start_time)
            end_dt = datetime.datetime.combine(datetime.date.today(), self.end_time)
            total_minutes = int((end_dt - start_dt).total_seconds() // 60)
            if total_minutes > 12 * 60:
                raise ValidationError({'end_time': 'Working hours cannot exceed 12 hours.'})
            if total_minutes % self.slot_duration != 0:
                raise ValidationError({'slot_duration': 'Slot duration must divide the working-hour range evenly.'})

        if not 10 <= self.slot_duration <= 60:
            raise ValidationError({'slot_duration': 'Slot duration must be between 10 and 60 minutes.'})

        if not self.working_days:
            raise ValidationError({'working_days': 'Select at least one working day.'})

        invalid_days = [day for day in self.working_days if day not in range(7)]
        if invalid_days:
            raise ValidationError({'working_days': 'Working days contain invalid values.'})

    @property
    def working_day_labels(self):
        day_map = dict(WEEKDAY_CHOICES)
        return [day_map[day] for day in self.working_days if day in day_map]

    def works_on(self, target_date):
        return self.is_active and target_date.weekday() in self.working_days

    def daily_capacity(self):
        start_dt = datetime.datetime.combine(datetime.date.today(), self.start_time)
        end_dt = datetime.datetime.combine(datetime.date.today(), self.end_time)
        total_minutes = int((end_dt - start_dt).total_seconds() // 60)
        generated_slots = total_minutes // self.slot_duration
        return min(generated_slots, self.max_appointments_per_day)


class AppointmentSlot(models.Model):
    provider = models.ForeignKey(
        'accounts.CustomUser',
        on_delete=models.CASCADE,
        related_name='appointment_slots',
        limit_choices_to={'role': 'PROVIDER'},
    )
    date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    is_booked = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['date', 'start_time']
        constraints = [
            models.UniqueConstraint(
                fields=['provider', 'date', 'start_time'],
                name='unique_provider_slot_start',
            ),
        ]

    def __str__(self):
        return f"{self.provider.username} | {self.date} | {self.start_time} - {self.end_time}"

    @property
    def starts_at(self):
        naive_dt = datetime.datetime.combine(self.date, self.start_time)
        if timezone.is_naive(naive_dt):
            return timezone.make_aware(naive_dt, timezone.get_current_timezone())
        return naive_dt

    @property
    def is_past(self):
        return self.starts_at <= timezone.now()


class Appointment(models.Model):
    STATUS_CHOICES = (
        ('PENDING', 'Pending'),
        ('APPROVED', 'Approved'),
        ('REJECTED', 'Rejected'),
        ('COMPLETED', 'Completed'),
        ('CANCELLED', 'Cancelled'),
    )
    user = models.ForeignKey(
        'accounts.CustomUser',
        on_delete=models.CASCADE,
        related_name='user_appointments',
        limit_choices_to={'role': 'USER'},
    )
    provider = models.ForeignKey(
        'accounts.CustomUser',
        on_delete=models.CASCADE,
        related_name='provider_appointments',
        limit_choices_to={'role': 'PROVIDER'},
    )
    service = models.ForeignKey(
        'services.Service',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='appointments',
    )
    service_category = models.ForeignKey(
        'services.ServiceCategory',
        on_delete=models.SET_NULL,
        null=True,
        related_name='appointments',
    )
    availability = models.OneToOneField(
        Availability,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='appointment',
    )
    slot = models.ForeignKey(
        AppointmentSlot,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='appointments',
    )
    date = models.DateField()
    time_slot = models.CharField(max_length=50)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='PENDING')
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Apt: {self.user.username} -> {self.provider.username} | {self.date} | {self.status}"

    @property
    def can_cancel(self):
        if self.status not in ('PENDING', 'APPROVED'):
            return False

        start_time_text = self.time_slot.split(' - ')[0]
        try:
            start_time = datetime.datetime.strptime(start_time_text, '%H:%M').time()
        except ValueError:
            start_time = timezone.localtime().time()
        slot_datetime = timezone.make_aware(
            datetime.datetime.combine(self.date, start_time),
            timezone.get_current_timezone(),
        )
        return timezone.now() < slot_datetime

    @property
    def active_slot(self):
        return self.slot or self.availability
