from django.contrib import admin

from .models import Airline, Flight, Hotel, PackageDay, TravelPackage


@admin.register(Airline)
class AirlineAdmin(admin.ModelAdmin):
    list_display = ('name', 'code')
    search_fields = ('name', 'code')


@admin.register(Flight)
class FlightAdmin(admin.ModelAdmin):
    list_display = (
        'flight_number',
        'airline',
        'origin',
        'destination',
        'departure_time',
        'cabin_class',
        'price',
        'available_seats',
        'is_active',
    )
    list_filter = ('airline', 'cabin_class', 'origin', 'destination', 'is_active')
    search_fields = ('flight_number', 'origin', 'destination', 'airline__name')
    list_editable = ('is_active',)
    ordering = ('departure_time',)


@admin.register(Hotel)
class HotelAdmin(admin.ModelAdmin):
    list_display = (
        'name',
        'city',
        'star_rating',
        'price_per_night',
        'available_rooms',
        'is_active',
    )
    list_filter = ('city', 'star_rating', 'is_active')
    search_fields = ('name', 'city', 'address', 'amenities')
    list_editable = ('is_active',)


class PackageDayInline(admin.TabularInline):
    model = PackageDay
    extra = 1
    ordering = ('day_number',)


@admin.register(TravelPackage)
class TravelPackageAdmin(admin.ModelAdmin):
    list_display = (
        'title',
        'destination',
        'category',
        'duration_days',
        'price_per_person',
        'available_slots',
        'is_featured',
        'is_active',
    )
    list_filter = ('category', 'destination', 'is_featured', 'is_active')
    search_fields = ('title', 'destination', 'overview', 'inclusions')
    list_editable = ('is_featured', 'is_active')
    inlines = [PackageDayInline]
