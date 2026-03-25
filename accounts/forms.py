"""
Forms for accounts app - Registration, Login, Profile.
All form fields include form-control CSS class for styling.
"""
from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth import get_user_model
from .models import ServiceProviderProfile
from services.models import ServiceCategory

User = get_user_model()

WIDGET_ATTRS = {'class': 'form-control'}
PASSWORD_ATTRS = {'class': 'form-control', 'placeholder': ''}


class UserRegistrationForm(UserCreationForm):
    email = forms.EmailField(required=True, widget=forms.EmailInput(attrs={**WIDGET_ATTRS, 'placeholder': 'Email'}))
    phone = forms.CharField(max_length=15, required=False, widget=forms.TextInput(attrs={**WIDGET_ATTRS, 'placeholder': 'Phone (optional)'}))

    class Meta:
        model = User
        fields = ['username', 'email', 'phone', 'password1', 'password2']
        widgets = {'username': forms.TextInput(attrs={**WIDGET_ATTRS, 'placeholder': 'Username'})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['password1'].widget.attrs.update({'class': 'form-control', 'placeholder': 'Password (min 8 chars)'})
        self.fields['password2'].widget.attrs.update({'class': 'form-control', 'placeholder': 'Confirm Password'})

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError('An account with this email already exists.')
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        user.phone = self.cleaned_data.get('phone', '')
        user.role = 'USER'
        if commit:
            user.save()
        return user


class ProviderRegistrationForm(UserCreationForm):
    email = forms.EmailField(required=True, widget=forms.EmailInput(attrs={**WIDGET_ATTRS, 'placeholder': 'Email'}))
    phone = forms.CharField(max_length=15, widget=forms.TextInput(attrs={**WIDGET_ATTRS, 'placeholder': 'Phone'}))
    address = forms.CharField(widget=forms.Textarea(attrs={**WIDGET_ATTRS, 'rows': 3, 'placeholder': 'Full address'}))
    qualification = forms.CharField(max_length=200, widget=forms.TextInput(attrs={**WIDGET_ATTRS, 'placeholder': 'e.g. MBBS, BDS, etc.'}))
    experience = forms.IntegerField(min_value=0, max_value=50, widget=forms.NumberInput(attrs={**WIDGET_ATTRS, 'placeholder': 'Years of experience'}))
    about = forms.CharField(widget=forms.Textarea(attrs={**WIDGET_ATTRS, 'rows': 4, 'placeholder': 'Brief about yourself...'}), required=False)
    service_category = forms.ModelChoiceField(
        queryset=ServiceCategory.objects.filter(is_active=True),
        empty_label='-- Select Service Category --',
        widget=forms.Select(attrs=WIDGET_ATTRS)
    )
    profile_image = forms.ImageField(required=False)
    verification_document = forms.FileField(required=False)

    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2']
        widgets = {'username': forms.TextInput(attrs={**WIDGET_ATTRS, 'placeholder': 'Username'})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['password1'].widget.attrs.update({'class': 'form-control', 'placeholder': 'Password'})
        self.fields['password2'].widget.attrs.update({'class': 'form-control', 'placeholder': 'Confirm Password'})

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError('An account with this email already exists.')
        return email

    def clean_phone(self):
        phone = self.cleaned_data.get('phone', '').strip()
        if not phone.isdigit():
            raise forms.ValidationError('Phone number must contain only digits.')
        return phone

    def clean_profile_image(self):
        image = self.cleaned_data.get('profile_image')
        if image and hasattr(image, 'content_type') and not image.content_type.startswith('image/'):
            raise forms.ValidationError('Profile photo must be an image file.')
        return image

    def clean_verification_document(self):
        document = self.cleaned_data.get('verification_document')
        allowed_types = {
            'application/pdf',
            'image/jpeg',
            'image/png',
            'image/webp',
        }
        if document and getattr(document, 'content_type', None) not in allowed_types:
            raise forms.ValidationError('Document must be PDF, JPG, PNG, or WEBP.')
        return document

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        user.role = 'PROVIDER'
        if commit:
            user.save()
            ServiceProviderProfile.objects.create(
                user=user,
                phone=self.cleaned_data['phone'],
                address=self.cleaned_data['address'],
                qualification=self.cleaned_data['qualification'],
                experience=self.cleaned_data['experience'],
                about=self.cleaned_data.get('about', ''),
                service_category=self.cleaned_data['service_category'],
                verification_status='PENDING',
                profile_image=self.cleaned_data.get('profile_image'),
                verification_document=self.cleaned_data.get('verification_document'),
            )
        return user


class CustomLoginForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].widget.attrs.update({
            'class': 'form-control', 
            'placeholder': 'Username or Email', 
            'autofocus': True
        })
        self.fields['username'].label = "Username or Email"
        self.fields['password'].widget.attrs.update({
            'class': 'form-control', 
            'placeholder': 'Password'
        })


class UserProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email', 'phone', 'profile_picture']
        widgets = {
            'first_name': forms.TextInput(attrs=WIDGET_ATTRS),
            'last_name': forms.TextInput(attrs=WIDGET_ATTRS),
            'email': forms.EmailInput(attrs=WIDGET_ATTRS),
            'phone': forms.TextInput(attrs=WIDGET_ATTRS),
        }

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if User.objects.filter(email=email).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError('This email is already associated with another account.')
        return email


class ProviderProfileForm(forms.ModelForm):
    class Meta:
        model = ServiceProviderProfile
        fields = ['phone', 'address', 'qualification', 'experience', 'about', 'service_category', 'profile_image', 'verification_document']
        widgets = {
            'phone': forms.TextInput(attrs=WIDGET_ATTRS),
            'address': forms.Textarea(attrs={**WIDGET_ATTRS, 'rows': 3}),
            'qualification': forms.TextInput(attrs=WIDGET_ATTRS),
            'experience': forms.NumberInput(attrs=WIDGET_ATTRS),
            'about': forms.Textarea(attrs={**WIDGET_ATTRS, 'rows': 4}),
            'service_category': forms.Select(attrs=WIDGET_ATTRS),
        }

    def clean_phone(self):
        phone = self.cleaned_data.get('phone', '').strip()
        if not phone.isdigit():
            raise forms.ValidationError('Phone number must contain only digits.')
        return phone

    def clean_profile_image(self):
        image = self.cleaned_data.get('profile_image')
        if image and hasattr(image, 'content_type') and not image.content_type.startswith('image/'):
            raise forms.ValidationError('Profile photo must be an image file.')
        return image

    def clean_verification_document(self):
        document = self.cleaned_data.get('verification_document')
        allowed_types = {
            'application/pdf',
            'image/jpeg',
            'image/png',
            'image/webp',
        }
        if document and getattr(document, 'content_type', None) not in allowed_types:
            raise forms.ValidationError('Document must be PDF, JPG, PNG, or WEBP.')
        return document


class ServiceCategoryForm(forms.ModelForm):
    class Meta:
        model = ServiceCategory
        fields = ['name', 'description', 'icon', 'is_active']
        widgets = {
            'name': forms.TextInput(attrs=WIDGET_ATTRS),
            'description': forms.Textarea(attrs={**WIDGET_ATTRS, 'rows': 3}),
            'icon': forms.TextInput(attrs={**WIDGET_ATTRS, 'placeholder': 'e.g. fas fa-briefcase'}),
        }
