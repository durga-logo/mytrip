from datetime import datetime, time, timedelta
from decimal import Decimal
from io import StringIO

from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from core.models import Airline, Flight, Hotel, TravelPackage


class CatalogTests(TestCase):
    def setUp(self):
        self.tz = timezone.get_current_timezone()
        self.today = timezone.localdate()
        self.airline_a = Airline.objects.create(name='TestAir', code='TA')
        self.airline_b = Airline.objects.create(name='BudgetFly', code='BF')

        def dt(days, hr, mn):
            return timezone.make_aware(datetime.combine(self.today + timedelta(days=days), time(hr, mn)), self.tz)

        self.f_exp = Flight.objects.create(
            airline=self.airline_a,
            flight_number='TA-100',
            origin='Delhi',
            destination='Goa',
            departure_time=dt(5, 8, 0),
            arrival_time=dt(5, 10, 30),
            cabin_class='ECONOMY',
            price=Decimal('5500.00'),
            total_seats=100,
            available_seats=80,
        )
        self.f_cheap = Flight.objects.create(
            airline=self.airline_b,
            flight_number='BF-200',
            origin='Delhi',
            destination='Goa',
            departure_time=dt(5, 14, 0),
            arrival_time=dt(5, 18, 0),
            cabin_class='ECONOMY',
            price=Decimal('3200.00'),
            total_seats=100,
            available_seats=50,
            stops=1,
        )
        self.f_other = Flight.objects.create(
            airline=self.airline_a,
            flight_number='TA-300',
            origin='Mumbai',
            destination='Jaipur',
            departure_time=dt(6, 9, 0),
            arrival_time=dt(6, 11, 0),
            cabin_class='ECONOMY',
            price=Decimal('4100.00'),
            total_seats=80,
            available_seats=60,
        )

        self.h_lux = Hotel.objects.create(
            name='Grand Palace', city='Jaipur', address='1 Main Rd',
            star_rating=5, price_per_night=Decimal('9000.00'),
            total_rooms=20, available_rooms=10, description='Luxury stay',
        )
        self.h_mid = Hotel.objects.create(
            name='City Inn', city='Jaipur', address='2 Main Rd',
            star_rating=3, price_per_night=Decimal('2500.00'),
            total_rooms=30, available_rooms=20, description='Budget stay',
        )
        self.h_goa = Hotel.objects.create(
            name='Beach Villa', city='Goa', address='3 Shore Rd',
            star_rating=4, price_per_night=Decimal('4800.00'),
            total_rooms=15, available_rooms=8, description='Beachfront',
        )

        self.pkg_vac = TravelPackage.objects.create(
            title='Goa Fun', destination='Goa', category='VACATION',
            duration_days=4, duration_nights=3, price_per_person=Decimal('15000.00'),
            max_travelers=20, available_slots=15, inclusions='Hotel\nBreakfast', overview='Sun and sand',
            is_featured=True,
        )
        self.pkg_biz = TravelPackage.objects.create(
            title='Mumbai Biz', destination='Mumbai', category='BUSINESS',
            duration_days=2, duration_nights=1, price_per_person=Decimal('11000.00'),
            max_travelers=15, available_slots=10, inclusions='Hotel\nBoardroom', overview='Work trip',
        )

    def test_home_page_loads(self):
        resp = self.client.get(reverse('core:home'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'MY ')
        self.assertContains(resp, 'TRIP')
        self.assertContains(resp, 'Goa Fun')

    def test_flight_search_filter_and_price_sort(self):
        resp = self.client.get(reverse('core:flight_list'), {
            'origin': 'Delhi',
            'destination': 'Goa',
            'sort': 'price_asc',
        })
        self.assertEqual(resp.status_code, 200)
        flights = list(resp.context['page_obj'].object_list)
        self.assertEqual([f.flight_number for f in flights], ['BF-200', 'TA-100'])

        resp_desc = self.client.get(reverse('core:flight_list'), {
            'origin': 'Delhi',
            'destination': 'Goa',
            'sort': 'price_desc',
        })
        flights_desc = list(resp_desc.context['page_obj'].object_list)
        self.assertEqual([f.flight_number for f in flights_desc], ['TA-100', 'BF-200'])

        resp_airline = self.client.get(reverse('core:flight_list'), {'airline': self.airline_b.pk})
        self.assertEqual(len(resp_airline.context['page_obj'].object_list), 1)
        self.assertEqual(resp_airline.context['page_obj'].object_list[0].flight_number, 'BF-200')

    def test_hotel_search_filter_and_sort(self):
        resp = self.client.get(reverse('core:hotel_list'), {
            'city': 'Jaipur',
            'min_price': '2000',
            'max_price': '10000',
            'sort': 'price_asc',
        })
        self.assertEqual(resp.status_code, 200)
        hotels = list(resp.context['page_obj'].object_list)
        self.assertEqual([h.name for h in hotels], ['City Inn', 'Grand Palace'])

        resp_star = self.client.get(reverse('core:hotel_list'), {'city': 'Jaipur', 'star_rating': '5'})
        self.assertEqual([h.name for h in resp_star.context['page_obj'].object_list], ['Grand Palace'])

    def test_package_filtering(self):
        resp = self.client.get(reverse('core:package_list'), {'category': 'BUSINESS'})
        self.assertEqual(resp.status_code, 200)
        pkgs = list(resp.context['page_obj'].object_list)
        self.assertEqual([p.title for p in pkgs], ['Mumbai Biz'])

    def test_seed_data_command_is_idempotent(self):
        out = StringIO()
        call_command('seed_data', stdout=out)
        count_flights_1 = Flight.objects.count()
        count_hotels_1 = Hotel.objects.count()
        count_pkgs_1 = TravelPackage.objects.count()

        call_command('seed_data', stdout=StringIO())
        self.assertEqual(Flight.objects.count(), count_flights_1)
        self.assertEqual(Hotel.objects.count(), count_hotels_1)
        self.assertEqual(TravelPackage.objects.count(), count_pkgs_1)
        self.assertIn('admin', out.getvalue())
