from datetime import timedelta

from django import forms
from django.utils import timezone

from .models import Booking, Itinerary, ItineraryItem


class FlightBookingForm(forms.Form):
    passengers = forms.IntegerField(
        min_value=1,
        max_value=20,
        initial=1,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'min': 1, 'max': 20}),
    )
    special_requests = forms.CharField(
        required=False,
        max_length=300,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Window seat, meal preference, etc.'}),
    )


class HotelBookingForm(forms.Form):
    check_in_date = forms.DateField(
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
    )
    check_out_date = forms.DateField(
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
    )
    rooms = forms.IntegerField(
        min_value=1,
        max_value=10,
        initial=1,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'min': 1, 'max': 10}),
    )
    special_requests = forms.CharField(
        required=False,
        max_length=300,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Early check-in, extra bed, etc.'}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        today = timezone.localdate()
        self.fields['check_in_date'].initial = today + timedelta(days=3)
        self.fields['check_out_date'].initial = today + timedelta(days=5)

    def clean(self):
        cleaned = super().clean()
        ci = cleaned.get('check_in_date')
        co = cleaned.get('check_out_date')
        if ci and ci < timezone.localdate():
            self.add_error('check_in_date', 'Check-in date cannot be in the past.')
        if ci and co and co <= ci:
            self.add_error('check_out_date', 'Check-out date must be after check-in date.')
        return cleaned


class PackageBookingForm(forms.Form):
    travel_date = forms.DateField(
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
    )
    travelers = forms.IntegerField(
        min_value=1,
        max_value=20,
        initial=1,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'min': 1, 'max': 20}),
    )
    special_requests = forms.CharField(
        required=False,
        max_length=300,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Dietary needs, room sharing, etc.'}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['travel_date'].initial = timezone.localdate() + timedelta(days=7)

    def clean_travel_date(self):
        d = self.cleaned_data['travel_date']
        if d < timezone.localdate():
            raise forms.ValidationError('Travel date cannot be in the past.')
        return d


class ItineraryForm(forms.ModelForm):
    class Meta:
        model = Itinerary
        fields = ('title', 'destination', 'start_date', 'end_date', 'notes')
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Summer Goa Trip'}),
            'destination': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Goa'}),
            'start_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'end_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Packing checklist, trip goals...'}),
        }

    def clean(self):
        cleaned = super().clean()
        s = cleaned.get('start_date')
        e = cleaned.get('end_date')
        if s and e and e < s:
            self.add_error('end_date', 'End date cannot be earlier than start date.')
        return cleaned


class ItineraryItemForm(forms.ModelForm):
    class Meta:
        model = ItineraryItem
        fields = ('day_number', 'item_type', 'title', 'location', 'start_time', 'notes', 'booking')
        widgets = {
            'day_number': forms.NumberInput(attrs={'class': 'form-control', 'min': 1}),
            'item_type': forms.Select(attrs={'class': 'form-select'}),
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Sunset Cruise or Check-in'}),
            'location': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Baga Beach / DEL Airport'}),
            'start_time': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'booking': forms.Select(attrs={'class': 'form-select'}),
        }

    def __init__(self, *args, user=None, itinerary=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.itinerary = itinerary
        if user is not None:
            self.fields['booking'].queryset = Booking.objects.filter(user=user).exclude(status=Booking.Status.CANCELLED)
        else:
            self.fields['booking'].queryset = Booking.objects.none()
        self.fields['booking'].required = False
        self.fields['booking'].empty_label = 'Optional: link a booking'
        if itinerary:
            self.fields['day_number'].widget.attrs['max'] = itinerary.total_days

    def clean_day_number(self):
        day = self.cleaned_data['day_number']
        if self.itinerary and (day < 1 or day > self.itinerary.total_days):
            raise forms.ValidationError(f'Day number must be between 1 and {self.itinerary.total_days}.')
        return day
