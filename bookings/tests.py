from datetime import datetime, time, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from bookings.models import Booking, Itinerary, ItineraryItem
from core.models import Airline, Flight, Hotel, TravelPackage

User = get_user_model()


class BookingsAndItineraryTests(TestCase):
    def setUp(self):
        self.today = timezone.localdate()
        self.user = User.objects.create_user(username='bob', email='bob@example.com', password='Password@123')
        self.other = User.objects.create_user(username='eve', email='eve@example.com', password='Password@123')

        self.airline = Airline.objects.create(name='JetTest', code='JT')
        dep = timezone.make_aware(
            datetime.combine(self.today + timedelta(days=6), time(11, 0)),
            timezone.get_current_timezone(),
        )
        self.flight = Flight.objects.create(
            airline=self.airline,
            flight_number='JT-505',
            origin='Delhi',
            destination='Mumbai',
            departure_time=dep,
            arrival_time=dep + timedelta(hours=2, minutes=15),
            price=Decimal('3500.00'),
            total_seats=10,
            available_seats=5,
        )
        self.hotel = Hotel.objects.create(
            name='Ocean Pearl', city='Goa', address='Beach Rd',
            star_rating=4, price_per_night=Decimal('5000.00'),
            total_rooms=10, available_rooms=4, description='Seaside stay',
        )
        self.package = TravelPackage.objects.create(
            title='Goa Bliss', destination='Goa', category='VACATION',
            duration_days=4, duration_nights=3, price_per_person=Decimal('12000.00'),
            max_travelers=10, available_slots=3, inclusions='Stay\nMeals', overview='Fun package',
        )

    def test_booking_requires_login(self):
        resp = self.client.get(reverse('bookings:book_flight', args=[self.flight.pk]))
        self.assertEqual(resp.status_code, 302)

    def test_flight_booking_and_cancellation_restore_seats(self):
        self.client.force_login(self.user)
        # Over-capacity rejected
        bad = self.client.post(reverse('bookings:book_flight', args=[self.flight.pk]), {'passengers': 9})
        self.assertEqual(bad.status_code, 200)
        self.assertContains(bad, 'Only 5 seat(s) remain')
        self.assertEqual(Booking.objects.count(), 0)

        # Valid booking
        resp = self.client.post(reverse('bookings:book_flight', args=[self.flight.pk]), {'passengers': 2})
        booking = Booking.objects.get()
        self.assertRedirects(resp, reverse('bookings:booking_detail', args=[booking.pk]))
        self.assertEqual(booking.total_price, Decimal('7000.00'))
        self.flight.refresh_from_db()
        self.assertEqual(self.flight.available_seats, 3)

        # Cross-user access blocked
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(reverse('bookings:booking_detail', args=[booking.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse('bookings:cancel_booking', args=[booking.pk])).status_code, 404)

        # Owner cancels -> seats restored
        self.client.force_login(self.user)
        self.client.post(reverse('bookings:cancel_booking', args=[booking.pk]))
        booking.refresh_from_db()
        self.flight.refresh_from_db()
        self.assertEqual(booking.status, Booking.Status.CANCELLED)
        self.assertEqual(self.flight.available_seats, 5)

    def test_hotel_booking_cost_and_date_validation(self):
        self.client.force_login(self.user)
        # Invalid check-out <= check-in
        bad = self.client.post(reverse('bookings:book_hotel', args=[self.hotel.pk]), {
            'check_in_date': (self.today + timedelta(days=5)).isoformat(),
            'check_out_date': (self.today + timedelta(days=4)).isoformat(),
            'rooms': 1,
        })
        self.assertEqual(bad.status_code, 200)
        self.assertContains(bad, 'Check-out date must be after check-in date')

        # Valid: 3 nights × 2 rooms × 5000 = 30000
        self.client.post(reverse('bookings:book_hotel', args=[self.hotel.pk]), {
            'check_in_date': (self.today + timedelta(days=3)).isoformat(),
            'check_out_date': (self.today + timedelta(days=6)).isoformat(),
            'rooms': 2,
        })
        booking = Booking.objects.get()
        self.assertEqual(booking.total_price, Decimal('30000.00'))
        self.hotel.refresh_from_db()
        self.assertEqual(self.hotel.available_rooms, 2)

    def test_package_booking(self):
        self.client.force_login(self.user)
        self.client.post(reverse('bookings:book_package', args=[self.package.pk]), {
            'travel_date': (self.today + timedelta(days=10)).isoformat(),
            'travelers': 2,
        })
        booking = Booking.objects.get()
        self.assertEqual(booking.total_price, Decimal('24000.00'))
        self.package.refresh_from_db()
        self.assertEqual(self.package.available_slots, 1)

    def test_itinerary_crud_and_items(self):
        self.client.force_login(self.user)
        resp = self.client.post(reverse('bookings:itinerary_list'), {
            'title': 'Goa Getaway',
            'destination': 'Goa',
            'start_date': (self.today + timedelta(days=5)).isoformat(),
            'end_date': (self.today + timedelta(days=7)).isoformat(),
            'notes': 'Bring shades',
        })
        itin = Itinerary.objects.get()
        self.assertRedirects(resp, reverse('bookings:itinerary_detail', args=[itin.pk]))
        self.assertEqual(itin.total_days, 3)

        # Add item
        self.client.post(reverse('bookings:itinerary_add_item', args=[itin.pk]), {
            'day_number': 2,
            'item_type': 'ACTIVITY',
            'title': 'Beach Kayaking',
            'location': 'Palolem',
        })
        self.assertEqual(itin.items.count(), 1)
        item = itin.items.first()

        # Quick-save flight option
        self.client.post(reverse('bookings:add_to_itinerary'), {
            'itinerary_id': itin.pk,
            'flight_id': self.flight.pk,
            'day_number': 1,
        })
        self.assertEqual(itin.items.count(), 2)

        # Remove item
        self.client.post(reverse('bookings:itinerary_remove_item', args=[itin.pk, item.pk]))
        self.assertEqual(ItineraryItem.objects.count(), 1)

        # Ownership check
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(reverse('bookings:itinerary_detail', args=[itin.pk])).status_code, 404)
