import secrets
import string
from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models

from core.models import Flight, Hotel, TravelPackage


def generate_reference_code() -> str:
    alphabet = string.ascii_uppercase + string.digits
    token = ''.join(secrets.choice(alphabet) for _ in range(6))
    return f'VH-{token}'


class Booking(models.Model):
    class BookingType(models.TextChoices):
        FLIGHT = 'FLIGHT', 'Flight'
        HOTEL = 'HOTEL', 'Hotel'
        PACKAGE = 'PACKAGE', 'Travel Package'

    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        CONFIRMED = 'CONFIRMED', 'Confirmed'
        CANCELLED = 'CANCELLED', 'Cancelled'

    reference_code = models.CharField(
        max_length=16,
        unique=True,
        default=generate_reference_code,
        db_index=True,
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='bookings',
    )
    booking_type = models.CharField(max_length=12, choices=BookingType.choices, db_index=True)
    flight = models.ForeignKey(
        Flight,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='bookings',
    )
    hotel = models.ForeignKey(
        Hotel,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='bookings',
    )
    package = models.ForeignKey(
        TravelPackage,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='bookings',
    )
    travel_date = models.DateField(null=True, blank=True)
    check_in_date = models.DateField(null=True, blank=True)
    check_out_date = models.DateField(null=True, blank=True)
    quantity = models.PositiveIntegerField(
        default=1,
        validators=[MinValueValidator(1)],
        help_text='Passengers (flight/package) or rooms (hotel).',
    )
    unit_price = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    total_price = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    status = models.CharField(
        max_length=12,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )
    special_requests = models.CharField(max_length=300, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'status']),
            models.Index(fields=['booking_type', 'status']),
        ]

    @property
    def item_title(self) -> str:
        if self.booking_type == self.BookingType.FLIGHT and self.flight:
            return f'{self.flight.flight_number}: {self.flight.origin} → {self.flight.destination}'
        if self.booking_type == self.BookingType.HOTEL and self.hotel:
            return f'{self.hotel.name} ({self.hotel.city})'
        if self.booking_type == self.BookingType.PACKAGE and self.package:
            return self.package.title
        return 'Reservation'

    @property
    def nights_count(self) -> int:
        if self.check_in_date and self.check_out_date:
            return max(0, (self.check_out_date - self.check_in_date).days)
        return 0

    @property
    def quantity_label(self) -> str:
        if self.booking_type == self.BookingType.HOTEL:
            unit = 'room' if self.quantity == 1 else 'rooms'
            nights = self.nights_count
            n_unit = 'night' if nights == 1 else 'nights'
            return f'{self.quantity} {unit} × {nights} {n_unit}'
        unit = 'traveler' if self.quantity == 1 else 'travelers'
        return f'{self.quantity} {unit}'

    @property
    def date_summary(self) -> str:
        if self.booking_type == self.BookingType.HOTEL and self.check_in_date and self.check_out_date:
            return f'{self.check_in_date:%d %b %Y} – {self.check_out_date:%d %b %Y}'
        if self.travel_date:
            return f'{self.travel_date:%d %b %Y}'
        return 'TBD'

    @property
    def status_badge_class(self) -> str:
        return {
            self.Status.CONFIRMED: 'success',
            self.Status.PENDING: 'warning text-dark',
            self.Status.CANCELLED: 'danger',
        }.get(self.status, 'secondary')

    def __str__(self):
        return f'{self.reference_code} ({self.user.username} - {self.item_title})'


class Itinerary(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='itineraries',
    )
    title = models.CharField(max_length=140)
    destination = models.CharField(max_length=120)
    start_date = models.DateField()
    end_date = models.DateField()
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['start_date', '-created_at']
        verbose_name_plural = 'Itineraries'

    def clean(self):
        super().clean()
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValidationError({'end_date': 'End date cannot be earlier than start date.'})

    @property
    def total_days(self) -> int:
        if self.start_date and self.end_date:
            return max(1, (self.end_date - self.start_date).days + 1)
        return 1

    def __str__(self):
        return f'{self.title} ({self.destination})'


class ItineraryItem(models.Model):
    class ItemType(models.TextChoices):
        FLIGHT = 'FLIGHT', 'Flight'
        HOTEL = 'HOTEL', 'Hotel'
        PACKAGE = 'PACKAGE', 'Package'
        ACTIVITY = 'ACTIVITY', 'Activity'

    itinerary = models.ForeignKey(
        Itinerary,
        on_delete=models.CASCADE,
        related_name='items',
    )
    day_number = models.PositiveSmallIntegerField(validators=[MinValueValidator(1)])
    item_type = models.CharField(
        max_length=12,
        choices=ItemType.choices,
        default=ItemType.ACTIVITY,
    )
    title = models.CharField(max_length=160)
    location = models.CharField(max_length=160, blank=True)
    start_time = models.TimeField(null=True, blank=True)
    notes = models.TextField(blank=True)
    booking = models.ForeignKey(
        Booking,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='itinerary_items',
    )
    flight = models.ForeignKey(
        Flight,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    hotel = models.ForeignKey(
        Hotel,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    package = models.ForeignKey(
        TravelPackage,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['day_number', 'start_time', 'id']

    @property
    def icon_class(self) -> str:
        return {
            self.ItemType.FLIGHT: 'bi-airplane-fill',
            self.ItemType.HOTEL: 'bi-building-fill',
            self.ItemType.PACKAGE: 'bi-luggage-fill',
            self.ItemType.ACTIVITY: 'bi-compass-fill',
        }.get(self.item_type, 'bi-pin-map-fill')

    @property
    def badge_color(self) -> str:
        return {
            self.ItemType.FLIGHT: 'primary',
            self.ItemType.HOTEL: 'info',
            self.ItemType.PACKAGE: 'warning text-dark',
            self.ItemType.ACTIVITY: 'success',
        }.get(self.item_type, 'secondary')

    def __str__(self):
        return f'Day {self.day_number}: {self.title}'
