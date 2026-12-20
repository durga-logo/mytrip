from django.contrib import admin

from .models import Booking, Itinerary, ItineraryItem


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = (
        'reference_code',
        'user',
        'booking_type',
        'item_title',
        'quantity',
        'total_price',
        'status',
        'created_at',
    )
    list_filter = ('booking_type', 'status', 'created_at')
    search_fields = ('reference_code', 'user__username', 'user__email')
    readonly_fields = ('reference_code', 'unit_price', 'total_price', 'created_at', 'updated_at')


class ItineraryItemInline(admin.TabularInline):
    model = ItineraryItem
    extra = 0


@admin.register(Itinerary)
class ItineraryAdmin(admin.ModelAdmin):
    list_display = ('title', 'user', 'destination', 'start_date', 'end_date')
    search_fields = ('title', 'destination', 'user__username')
    inlines = [ItineraryItemInline]
