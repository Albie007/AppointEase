from django import forms

from .models import Service

WIDGET_ATTRS = {'class': 'form-control'}


class ServiceForm(forms.ModelForm):
    class Meta:
        model = Service
        fields = ['service_name', 'category', 'description', 'price']
        widgets = {
            'service_name': forms.TextInput(attrs=WIDGET_ATTRS),
            'category': forms.Select(attrs=WIDGET_ATTRS),
            'description': forms.Textarea(attrs={**WIDGET_ATTRS, 'rows': 4}),
            'price': forms.NumberInput(attrs={**WIDGET_ATTRS, 'step': '0.01', 'min': '0'}),
        }
