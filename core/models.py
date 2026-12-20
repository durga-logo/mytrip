from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Airline(models.Model):
    name = models.CharField(max_length=100, unique=True)
    code = models.CharField(max_length=10, unique=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return f'{self.name} ({self.code})'


class Flight(models.Model):
    class CabinClass(models.TextChoices):
        ECONOMY = 'ECONOMY', 'Economy'
        PREMIUM_ECONOMY = 'PREMIUM_ECONOMY', 'Premium Economy'
        BUSINESS = 'BUSINESS', 'Business'

    airline = models.ForeignKey(
        Airline,
        on_delete=models.PROTECT,
        related_name='flights',
    )
    flight_number = models.CharField(max_length=20, unique=True)
    origin = models.CharField(max_length=100, db_index=True)
    origin_code = models.CharField(max_length=5, blank=True)
    destination = models.CharField(max_length=100, db_index=True)
    destination_code = models.CharField(max_length=5, blank=True)
    departure_time = models.DateTimeField(db_index=True)
    arrival_time = models.DateTimeField()
    cabin_class = models.CharField(
        max_length=20,
        choices=CabinClass.choices,
        default=CabinClass.ECONOMY,
    )
    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('1.00'))],
    )
    total_seats = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    available_seats = models.PositiveIntegerField()
    stops = models.PositiveSmallIntegerField(default=0)
    baggage_allowance = models.CharField(max_length=60, default='15 kg check-in + 7 kg cabin')
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['departure_time', 'price']
        indexes = [
            models.Index(fields=['origin', 'destination', 'departure_time']),
            models.Index(fields=['price']),
        ]

    def clean(self):
        super().clean()
        if self.departure_time and self.arrival_time and self.arrival_time <= self.departure_time:
            raise ValidationError({'arrival_time': 'Arrival time must be after departure time.'})
        if self.available_seats is not None and self.total_seats is not None:
            if self.available_seats > self.total_seats:
                raise ValidationError({'available_seats': 'Available seats cannot exceed total seats.'})

    @property
    def duration_minutes(self) -> int:
        delta = self.arrival_time - self.departure_time
        return max(0, int(delta.total_seconds() // 60))

    @property
    def duration_display(self) -> str:
        total = self.duration_minutes
        hours, minutes = divmod(total, 60)
        return f'{hours}h {minutes:02d}m'

    @property
    def route_label(self) -> str:
        return f'{self.origin} to {self.destination}'

    @property
    def stops_label(self) -> str:
        if self.stops == 0:
            return 'Non-stop'
        return f'{self.stops} stop' if self.stops == 1 else f'{self.stops} stops'

    def __str__(self):
        return f'{self.flight_number}: {self.origin} → {self.destination}'


class Hotel(models.Model):
    name = models.CharField(max_length=150)
    city = models.CharField(max_length=100, db_index=True)
    address = models.CharField(max_length=250)
    star_rating = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        db_index=True,
    )
    price_per_night = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('1.00'))],
        db_index=True,
    )
    total_rooms = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    available_rooms = models.PositiveIntegerField()
    amenities = models.TextField(
        blank=True,
        help_text='Comma-separated amenities (e.g. Free Wi-Fi, Pool, Breakfast, Spa)',
    )
    description = models.TextField()
    theme_key = models.CharField(max_length=30, default='ocean')
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['price_per_night', '-star_rating', 'name']
        indexes = [
            models.Index(fields=['city', 'star_rating']),
        ]

    def clean(self):
        super().clean()
        if self.available_rooms is not None and self.total_rooms is not None:
            if self.available_rooms > self.total_rooms:
                raise ValidationError({'available_rooms': 'Available rooms cannot exceed total rooms.'})

    @property
    def amenity_list(self) -> list[str]:
        return [item.strip() for item in self.amenities.split(',') if item.strip()]

    @property
    def star_range(self) -> range:
        return range(self.star_rating)

    def __str__(self):
        return f'{self.name} ({self.city}, {self.star_rating}★)'


class TravelPackage(models.Model):
    class Category(models.TextChoices):
        VACATION = 'VACATION', 'Vacation'
        BUSINESS = 'BUSINESS', 'Business'

    title = models.CharField(max_length=160)
    destination = models.CharField(max_length=120, db_index=True)
    category = models.CharField(
        max_length=20,
        choices=Category.choices,
        default=Category.VACATION,
        db_index=True,
    )
    duration_days = models.PositiveSmallIntegerField(validators=[MinValueValidator(1)])
    duration_nights = models.PositiveSmallIntegerField(validators=[MinValueValidator(0)])
    price_per_person = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('1.00'))],
        db_index=True,
    )
    max_travelers = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    available_slots = models.PositiveIntegerField()
    inclusions = models.TextField(
        help_text='One inclusion per line or comma-separated.',
    )
    overview = models.TextField()
    theme_key = models.CharField(max_length=30, default='sunset')
    is_featured = models.BooleanField(default=False, db_index=True)
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-is_featured', 'price_per_person', 'title']

    def clean(self):
        super().clean()
        if self.available_slots is not None and self.max_travelers is not None:
            if self.available_slots > self.max_travelers:
                raise ValidationError({'available_slots': 'Available slots cannot exceed max travelers.'})

    @property
    def inclusion_list(self) -> list[str]:
        raw = self.inclusions.replace('\r', '\n')
        if '\n' in raw:
            return [item.strip(' •-') for item in raw.split('\n') if item.strip(' •-')]
        return [item.strip() for item in raw.split(',') if item.strip()]

    @property
    def duration_label(self) -> str:
        d = 'Day' if self.duration_days == 1 else 'Days'
        n = 'Night' if self.duration_nights == 1 else 'Nights'
        return f'{self.duration_days} {d} / {self.duration_nights} {n}'

    def __str__(self):
        return f'{self.title} — {self.destination}'


class PackageDay(models.Model):
    package = models.ForeignKey(
        TravelPackage,
        on_delete=models.CASCADE,
        related_name='days',
    )
    day_number = models.PositiveSmallIntegerField(validators=[MinValueValidator(1)])
    title = models.CharField(max_length=160)
    activities = models.TextField()

    class Meta:
        ordering = ['day_number']
        unique_together = ('package', 'day_number')

    def __str__(self):
        return f'{self.package.title} — Day {self.day_number}: {self.title}'
