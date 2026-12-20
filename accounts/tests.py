from datetime import datetime, time, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from bookings.models import Booking
from core.models import Airline, Flight, Hotel

User = get_user_model()


class AccountsAndAdminTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='alice', email='alice@example.com', password='StrongPassword@1',
            first_name='Alice',
        )
        self.admin = User.objects.create_user(
            username='boss', email='boss@example.com', password='StrongPassword@2',
            is_staff=True, is_superuser=True,
        )
        self.airline = Airline.objects.create(name='SkyTest', code='ST')
        dep = timezone.make_aware(
            datetime.combine(timezone.localdate() + timedelta(days=5), time(9, 0)),
            timezone.get_current_timezone(),
        )
        self.flight = Flight.objects.create(
            airline=self.airline,
            flight_number='ST-101',
            origin='Delhi',
            destination='Goa',
            departure_time=dep,
            arrival_time=dep + timedelta(hours=2),
            price=Decimal('4000.00'),
            total_seats=50,
            available_seats=48,
        )
        self.booking = Booking.objects.create(
            user=self.user,
            booking_type=Booking.BookingType.FLIGHT,
            flight=self.flight,
            travel_date=dep.date(),
            quantity=2,
            unit_price=Decimal('4000.00'),
            total_price=Decimal('8000.00'),
            status=Booking.Status.PENDING,
        )

    def test_register_login_logout_profile(self):
        resp = self.client.post(reverse('accounts:register'), {
            'username': 'newuser',
            'first_name': 'New',
            'last_name': 'Traveler',
            'email': 'new@example.com',
            'password1': 'SafePass@2026',
            'password2': 'SafePass@2026',
        })
        self.assertRedirects(resp, reverse('accounts:dashboard'))
        self.assertTrue(User.objects.filter(username='newuser').exists())

        resp_prof = self.client.post(reverse('accounts:profile'), {
            'first_name': 'Updated',
            'last_name': 'Traveler',
            'email': 'new@example.com',
            'phone': '9998887776',
            'preferred_city': 'Mumbai',
            'bio': 'Loves beaches',
        })
        self.assertRedirects(resp_prof, reverse('accounts:profile'))
        self.assertEqual(User.objects.get(username='newuser').first_name, 'Updated')

        resp_out = self.client.post(reverse('accounts:logout'))
        self.assertRedirects(resp_out, reverse('core:home'))

    def test_admin_dashboard_protection(self):
        # Anonymous redirected to login
        resp_anon = self.client.get(reverse('accounts:admin_dashboard'))
        self.assertEqual(resp_anon.status_code, 302)
        self.assertIn(reverse('accounts:login'), resp_anon.url)

        # Normal user denied (403)
        self.client.force_login(self.user)
        resp_user = self.client.get(reverse('accounts:admin_dashboard'))
        self.assertEqual(resp_user.status_code, 403)
        resp_action = self.client.post(reverse('accounts:admin_booking_status', args=[self.booking.pk, 'confirm']))
        self.assertEqual(resp_action.status_code, 403)

        # Staff user allowed
        self.client.force_login(self.admin)
        resp_admin = self.client.get(reverse('accounts:admin_dashboard'))
        self.assertEqual(resp_admin.status_code, 200)

    def test_admin_confirm_and_cancel_reflect_for_user(self):
        self.client.force_login(self.admin)
        resp = self.client.post(reverse('accounts:admin_booking_status', args=[self.booking.pk, 'confirm']))
        self.assertEqual(resp.status_code, 302)
        self.booking.refresh_from_db()
        self.assertEqual(self.booking.status, Booking.Status.CONFIRMED)

        # Verify user sees Confirmed status
        self.client.force_login(self.user)
        detail = self.client.get(reverse('bookings:booking_detail', args=[self.booking.pk]))
        self.assertContains(detail, 'Confirmed')

        # Admin cancels -> inventory restored
        self.client.force_login(self.admin)
        self.client.post(reverse('accounts:admin_booking_status', args=[self.booking.pk, 'cancel']))
        self.booking.refresh_from_db()
        self.flight.refresh_from_db()
        self.assertEqual(self.booking.status, Booking.Status.CANCELLED)
        self.assertEqual(self.flight.available_seats, 50)

    def test_admin_hotel_crud(self):
        self.client.force_login(self.admin)
        resp = self.client.post(reverse('accounts:admin_hotel_create'), {
            'name': 'Admin Created Hotel',
            'city': 'Pune',
            'address': '10 MG Road',
            'star_rating': 4,
            'price_per_night': '4500.00',
            'total_rooms': 25,
            'available_rooms': 25,
            'amenities': 'Wi-Fi, Pool',
            'description': 'Nice business hotel.',
            'theme_key': 'teal',
            'is_active': True,
        })
        self.assertRedirects(resp, reverse('accounts:admin_hotels'))
        hotel = Hotel.objects.get(name='Admin Created Hotel')
        self.client.post(reverse('accounts:admin_hotel_delete', args=[hotel.pk]))
        self.assertFalse(Hotel.objects.filter(pk=hotel.pk).exists())
