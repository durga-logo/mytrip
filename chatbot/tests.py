import json
from datetime import datetime, time, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from bookings.models import Booking
from core.models import Airline, Flight, Hotel, TravelPackage

User = get_user_model()


class ChatbotTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='chatuser', email='c@example.com', password='Password@123')
        airline = Airline.objects.create(name='ChatAir', code='CA')
        dep = timezone.make_aware(
            datetime.combine(timezone.localdate() + timedelta(days=5), time(10, 0)),
            timezone.get_current_timezone(),
        )
        self.flight = Flight.objects.create(
            airline=airline, flight_number='CA-777', origin='Delhi', destination='Goa',
            departure_time=dep, arrival_time=dep + timedelta(hours=2),
            price=Decimal('3999.00'), total_seats=100, available_seats=80,
        )
        Hotel.objects.create(
            name='Pink Haveli', city='Jaipur', address='Old City',
            star_rating=5, price_per_night=Decimal('7500.00'),
            total_rooms=20, available_rooms=10, description='Royal stay',
        )
        TravelPackage.objects.create(
            title='Goa Vacation Special', destination='Goa', category='VACATION',
            duration_days=4, duration_nights=3, price_per_person=Decimal('14999.00'),
            max_travelers=20, available_slots=12, inclusions='Hotel', overview='Great trip',
        )
        Booking.objects.create(
            user=self.user, booking_type=Booking.BookingType.FLIGHT, flight=self.flight,
            travel_date=dep.date(), quantity=1, unit_price=Decimal('3999.00'),
            total_price=Decimal('3999.00'), status=Booking.Status.CONFIRMED,
        )

    def _ask(self, msg):
        return self.client.post(
            reverse('chatbot:message_api'),
            data=json.dumps({'message': msg}),
            content_type='application/json',
        )

    def test_flight_search_query(self):
        resp = self._ask('Flights from Delhi to Goa')
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertTrue(len(data['cards']) >= 1)
        self.assertIn('CA-777', data['cards'][0]['title'])

    def test_hotel_search_query(self):
        resp = self._ask('5 star hotels in Jaipur')
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertTrue(any('Pink Haveli' in c['title'] for c in data['cards']))

    def test_package_search_query(self):
        resp = self._ask('vacation packages')
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(any('Goa Vacation Special' in c['title'] for c in resp.json()['cards']))

    def test_cancel_faq(self):
        resp = self._ask('How do I cancel a booking?')
        self.assertEqual(resp.status_code, 200)
        self.assertIn('Cancel Booking', resp.json()['reply'])

    def test_my_bookings_auth_vs_guest(self):
        guest_resp = self._ask('my bookings').json()
        self.assertIn('sign in', guest_resp['reply'].lower())

        self.client.force_login(self.user)
        user_resp = self._ask('my bookings').json()
        self.assertTrue(len(user_resp['cards']) == 1)
        self.assertEqual(user_resp['cards'][0]['badge'], 'Confirmed')

    def test_invalid_json_returns_400(self):
        resp = self.client.post(
            reverse('chatbot:message_api'),
            data='{bad json',
            content_type='application/json',
        )
        self.assertEqual(resp.status_code, 400)
