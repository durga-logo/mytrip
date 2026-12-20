from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.forms import inlineformset_factory

from core.models import Airline, Flight, Hotel, PackageDay, TravelPackage
from .models import UserProfile

User = get_user_model()


class BootstrapFormMixin:
    def _apply_bootstrap_styles(self):
        for field_name, field in self.fields.items():
            widget = field.widget
            if isinstance(widget, forms.CheckboxInput):
                widget.attrs['class'] = 'form-check-input'
            elif isinstance(widget, forms.Select):
                widget.attrs['class'] = 'form-select'
            else:
                existing = widget.attrs.get('class', '')
                if 'form-control' not in existing:
                    widget.attrs['class'] = f'{existing} form-control'.strip()


class RegisterForm(BootstrapFormMixin, UserCreationForm):
    email = forms.EmailField(required=True)
    first_name = forms.CharField(max_length=80, required=True)
    last_name = forms.CharField(max_length=80, required=False)

    class Meta:
        model = User
        fields = ('username', 'first_name', 'last_name', 'email', 'password1', 'password2')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_styles()

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('An account with this email address already exists.')
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        user.first_name = self.cleaned_data['first_name']
        user.last_name = self.cleaned_data['last_name']
        if commit:
            user.save()
            UserProfile.objects.get_or_create(user=user)
        return user


class LoginForm(BootstrapFormMixin, AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_styles()
        self.fields['username'].widget.attrs['placeholder'] = 'Username'
        self.fields['password'].widget.attrs['placeholder'] = 'Password'


class UserUpdateForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'email')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_styles()

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError('Another account already uses this email.')
        return email


class ProfileUpdateForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = UserProfile
        fields = ('phone', 'preferred_city', 'bio')
        widgets = {
            'bio': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Share your travel preferences...'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_styles()


class FlightAdminForm(BootstrapFormMixin, forms.ModelForm):
    departure_time = forms.DateTimeField(
        widget=forms.DateTimeInput(attrs={'type': 'datetime-local'}, format='%Y-%m-%dT%H:%M'),
        input_formats=['%Y-%m-%dT%H:%M', '%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M'],
    )
    arrival_time = forms.DateTimeField(
        widget=forms.DateTimeInput(attrs={'type': 'datetime-local'}, format='%Y-%m-%dT%H:%M'),
        input_formats=['%Y-%m-%dT%H:%M', '%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M'],
    )

    class Meta:
        model = Flight
        fields = (
            'airline', 'flight_number', 'origin', 'origin_code', 'destination', 'destination_code',
            'departure_time', 'arrival_time', 'cabin_class', 'price', 'total_seats',
            'available_seats', 'stops', 'baggage_allowance', 'is_active',
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_styles()


class HotelAdminForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Hotel
        fields = (
            'name', 'city', 'address', 'star_rating', 'price_per_night',
            'total_rooms', 'available_rooms', 'amenities', 'description',
            'theme_key', 'is_active',
        )
        widgets = {
            'amenities': forms.Textarea(attrs={'rows': 2}),
            'description': forms.Textarea(attrs={'rows': 3}),
            'theme_key': forms.Select(choices=[
                ('ocean', 'Ocean Blue'),
                ('teal', 'Lagoon Teal'),
                ('sunset', 'Sunset Coral'),
                ('amber', 'Heritage Amber'),
                ('navy', 'Executive Navy'),
                ('emerald', 'Garden Emerald'),
            ]),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_styles()


class TravelPackageAdminForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = TravelPackage
        fields = (
            'title', 'destination', 'category', 'duration_days', 'duration_nights',
            'price_per_person', 'max_travelers', 'available_slots', 'inclusions',
            'overview', 'theme_key', 'is_featured', 'is_active',
        )
        widgets = {
            'inclusions': forms.Textarea(attrs={'rows': 4, 'placeholder': 'One inclusion per line'}),
            'overview': forms.Textarea(attrs={'rows': 3}),
            'theme_key': forms.Select(choices=[
                ('ocean', 'Ocean Blue'),
                ('teal', 'Lagoon Teal'),
                ('sunset', 'Sunset Coral'),
                ('amber', 'Heritage Amber'),
                ('navy', 'Executive Navy'),
                ('emerald', 'Garden Emerald'),
            ]),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_styles()


class PackageDayForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = PackageDay
        fields = ('day_number', 'title', 'activities')
        widgets = {
            'activities': forms.Textarea(attrs={'rows': 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_styles()


PackageDayFormSet = inlineformset_factory(
    TravelPackage,
    PackageDay,
    form=PackageDayForm,
    extra=2,
    can_delete=True,
)
