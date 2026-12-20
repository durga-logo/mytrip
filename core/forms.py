from django import forms

from .models import Airline, Flight, TravelPackage


class FlightSearchForm(forms.Form):
    SORT_CHOICES = [
        ('price_asc', 'Price: Low to High'),
        ('price_desc', 'Price: High to Low'),
        ('departure_asc', 'Departure: Earliest'),
        ('duration_asc', 'Duration: Shortest'),
    ]

    origin = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Delhi', 'list': 'origin-cities'}),
    )
    destination = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Goa', 'list': 'dest-cities'}),
    )
    departure_date = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
    )
    airline = forms.ModelChoiceField(
        queryset=Airline.objects.all(),
        required=False,
        empty_label='All Airlines',
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    cabin_class = forms.ChoiceField(
        required=False,
        choices=[('', 'All Cabins')] + list(Flight.CabinClass.choices),
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    sort = forms.ChoiceField(
        required=False,
        choices=SORT_CHOICES,
        initial='price_asc',
        widget=forms.Select(attrs={'class': 'form-select'}),
    )


class HotelSearchForm(forms.Form):
    SORT_CHOICES = [
        ('price_asc', 'Price: Low to High'),
        ('price_desc', 'Price: High to Low'),
        ('rating_desc', 'Star Rating: Highest'),
        ('name_asc', 'Name: A to Z'),
    ]

    city = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Jaipur', 'list': 'hotel-cities'}),
    )
    min_price = forms.DecimalField(
        required=False,
        min_value=0,
        decimal_places=2,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Min / night'}),
    )
    max_price = forms.DecimalField(
        required=False,
        min_value=0,
        decimal_places=2,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Max / night'}),
    )
    star_rating = forms.ChoiceField(
        required=False,
        choices=[
            ('', 'Any Stars'),
            ('5', '5 Stars'),
            ('4', '4+ Stars'),
            ('3', '3+ Stars'),
        ],
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    sort = forms.ChoiceField(
        required=False,
        choices=SORT_CHOICES,
        initial='price_asc',
        widget=forms.Select(attrs={'class': 'form-select'}),
    )

    def clean(self):
        cleaned = super().clean()
        min_p = cleaned.get('min_price')
        max_p = cleaned.get('max_price')
        if min_p is not None and max_p is not None and min_p > max_p:
            raise forms.ValidationError('Minimum price cannot be greater than maximum price.')
        return cleaned


class PackageSearchForm(forms.Form):
    SORT_CHOICES = [
        ('price_asc', 'Price: Low to High'),
        ('price_desc', 'Price: High to Low'),
        ('duration_asc', 'Duration: Shortest'),
        ('duration_desc', 'Duration: Longest'),
    ]

    destination = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Bali, Goa, Singapore'}),
    )
    category = forms.ChoiceField(
        required=False,
        choices=[('', 'All Categories')] + list(TravelPackage.Category.choices),
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    max_price = forms.DecimalField(
        required=False,
        min_value=0,
        decimal_places=2,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Max price / person'}),
    )
    sort = forms.ChoiceField(
        required=False,
        choices=SORT_CHOICES,
        initial='price_asc',
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
