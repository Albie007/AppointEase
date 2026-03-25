"""
Appointment scheduling and booking forms.
"""
import datetime

from django import forms

from .models import ProviderSchedule, WEEKDAY_CHOICES

WIDGET_ATTRS = {'class': 'form-control'}


class ProviderScheduleForm(forms.ModelForm):
    working_days = forms.MultipleChoiceField(
        choices=WEEKDAY_CHOICES,
        widget=forms.CheckboxSelectMultiple,
        required=True,
    )
    slot_duration = forms.TypedChoiceField(
        choices=[(10, '10 minutes'), (15, '15 minutes'), (20, '20 minutes'), (30, '30 minutes'), (45, '45 minutes'), (60, '60 minutes')],
        coerce=int,
        widget=forms.Select(attrs=WIDGET_ATTRS),
    )

    class Meta:
        model = ProviderSchedule
        fields = ['working_days', 'start_time', 'end_time', 'slot_duration', 'max_appointments_per_day', 'is_active']
        widgets = {
            'start_time': forms.TimeInput(attrs={**WIDGET_ATTRS, 'type': 'time'}),
            'end_time': forms.TimeInput(attrs={**WIDGET_ATTRS, 'type': 'time'}),
            'max_appointments_per_day': forms.NumberInput(attrs={**WIDGET_ATTRS, 'min': 1, 'max': 50}),
        }

    def clean_working_days(self):
        return [int(day) for day in self.cleaned_data['working_days']]

    def clean(self):
        cleaned_data = super().clean()
        start_time = cleaned_data.get('start_time')
        end_time = cleaned_data.get('end_time')
        slot_duration = cleaned_data.get('slot_duration')

        if start_time and end_time:
            if end_time <= start_time:
                self.add_error('end_time', 'End time must be greater than start time.')
            else:
                start_dt = datetime.datetime.combine(datetime.date.today(), start_time)
                end_dt = datetime.datetime.combine(datetime.date.today(), end_time)
                total_minutes = int((end_dt - start_dt).total_seconds() // 60)
                if total_minutes > 12 * 60:
                    self.add_error('end_time', 'Working hours cannot exceed 12 hours.')
                if slot_duration and total_minutes < slot_duration:
                    self.add_error('slot_duration', 'Slot duration cannot exceed the working-hour window.')
                if slot_duration and total_minutes % slot_duration != 0:
                    self.add_error('slot_duration', 'Slot duration must divide the working-hour range evenly.')

        if slot_duration and not 10 <= slot_duration <= 60:
            self.add_error('slot_duration', 'Slot duration must be between 10 and 60 minutes.')
        return cleaned_data


class SlotDateForm(forms.Form):
    date = forms.DateField(
        widget=forms.DateInput(attrs={**WIDGET_ATTRS, 'type': 'date'}),
    )

    def clean_date(self):
        selected_date = self.cleaned_data['date']
        if selected_date < datetime.date.today():
            raise forms.ValidationError('Past dates cannot be selected.')
        return selected_date


class BookAppointmentForm(forms.Form):
    notes = forms.CharField(
        widget=forms.Textarea(attrs={**WIDGET_ATTRS, 'rows': 3, 'placeholder': 'Any special notes or requirements...'}),
        required=False,
        label='Notes (optional)',
    )
