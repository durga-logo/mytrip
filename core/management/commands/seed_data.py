from datetime import date, datetime, time, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import UserProfile
from bookings.models import Booking, Itinerary, ItineraryItem
from core.models import Airline, Flight, Hotel, PackageDay, TravelPackage

User = get_user_model()


class Command(BaseCommand):
    help = 'Seed sample airlines, flights, hotels, travel packages, demo users, and sample itinerary.'

    @transaction.atomic
    def handle(self, *args, **options):
        tz = timezone.get_current_timezone()
        today = timezone.localdate()

        # 1. Demo Accounts
        admin_user, admin_created = User.objects.get_or_create(
            username='admin',
            defaults={
                'email': 'admin@mytrip.local',
                'first_name': 'Priya',
                'last_name': 'Sharma',
                'is_staff': True,
                'is_superuser': True,
            },
        )
        if admin_created:
            admin_user.set_password('Admin@12345')
            admin_user.save()
        UserProfile.objects.get_or_create(
            user=admin_user,
            defaults={'phone': '+91 98100 00001', 'preferred_city': 'Delhi', 'bio': 'Platform Administrator'},
        )

        demo_user, demo_created = User.objects.get_or_create(
            username='demo_user',
            defaults={
                'email': 'alex.morgan@mytrip.local',
                'first_name': 'Alex',
                'last_name': 'Morgan',
                'is_staff': False,
                'is_superuser': False,
            },
        )
        if demo_created:
            demo_user.set_password('Demo@12345')
            demo_user.save()
        UserProfile.objects.get_or_create(
            user=demo_user,
            defaults={
                'phone': '+91 98200 11223',
                'preferred_city': 'Delhi',
                'bio': 'Frequent leisure and business traveler.',
            },
        )

        # 2. Airlines
        airlines_data = [
            ('AeroVista Airlines', 'AV'),
            ('SkyWing Express', 'SW'),
            ('Meridian Air', 'MA'),
            ('CloudJet', 'CJ'),
            ('Horizon Air', 'HA'),
        ]
        airlines = {}
        for name, code in airlines_data:
            obj, _ = Airline.objects.update_or_create(code=code, defaults={'name': name})
            airlines[code] = obj

        def make_dt(day_offset: int, hour: int, minute: int):
            return timezone.make_aware(datetime.combine(today + timedelta(days=day_offset), time(hour, minute)), tz)

        # 3. Flights (overlapping routes for price/duration comparison)
        flights_data = [
            ('AV-101', 'AV', 'Delhi', 'DEL', 'Goa', 'GOI', 5, 6, 30, 5, 9, 5, 'ECONOMY', '4899.00', 180, 142, 0),
            ('SW-204', 'SW', 'Delhi', 'DEL', 'Goa', 'GOI', 5, 10, 15, 5, 13, 0, 'ECONOMY', '4299.00', 160, 118, 0),
            ('MA-312', 'MA', 'Delhi', 'DEL', 'Goa', 'GOI', 5, 14, 20, 5, 18, 45, 'ECONOMY', '3999.00', 150, 96, 1),
            ('CJ-408', 'CJ', 'Delhi', 'DEL', 'Goa', 'GOI', 5, 18, 0, 5, 20, 25, 'BUSINESS', '11499.00', 40, 28, 0),
            ('AV-115', 'AV', 'Delhi', 'DEL', 'Mumbai', 'BOM', 6, 7, 15, 6, 9, 25, 'ECONOMY', '3799.00', 180, 154, 0),
            ('HA-502', 'HA', 'Delhi', 'DEL', 'Mumbai', 'BOM', 6, 12, 0, 6, 14, 20, 'PREMIUM_ECONOMY', '5899.00', 120, 84, 0),
            ('SW-219', 'SW', 'Delhi', 'DEL', 'Mumbai', 'BOM', 6, 16, 45, 6, 19, 0, 'ECONOMY', '3450.00', 165, 110, 0),
            ('MA-330', 'MA', 'Mumbai', 'BOM', 'Jaipur', 'JAI', 7, 8, 30, 7, 10, 15, 'ECONOMY', '3299.00', 140, 102, 0),
            ('CJ-421', 'CJ', 'Mumbai', 'BOM', 'Jaipur', 'JAI', 7, 15, 10, 7, 17, 50, 'ECONOMY', '2999.00', 150, 90, 1),
            ('HA-518', 'HA', 'Bengaluru', 'BLR', 'Goa', 'GOI', 8, 9, 0, 8, 10, 15, 'ECONOMY', '2699.00', 140, 115, 0),
            ('SW-240', 'SW', 'Bengaluru', 'BLR', 'Goa', 'GOI', 8, 17, 30, 8, 18, 50, 'ECONOMY', '2499.00', 150, 120, 0),
            ('AV-601', 'AV', 'Delhi', 'DEL', 'Dubai', 'DXB', 10, 8, 45, 10, 11, 20, 'ECONOMY', '14999.00', 220, 176, 0),
            ('MA-612', 'MA', 'Delhi', 'DEL', 'Dubai', 'DXB', 10, 21, 15, 10, 23, 55, 'BUSINESS', '36500.00', 48, 32, 0),
            ('CJ-701', 'CJ', 'Mumbai', 'BOM', 'Singapore', 'SIN', 12, 1, 30, 12, 9, 15, 'ECONOMY', '16999.00', 210, 165, 0),
            ('HA-715', 'HA', 'Mumbai', 'BOM', 'Singapore', 'SIN', 12, 11, 10, 12, 18, 50, 'PREMIUM_ECONOMY', '24500.00', 100, 74, 0),
            ('SW-808', 'SW', 'Delhi', 'DEL', 'Bengaluru', 'BLR', 9, 6, 45, 9, 9, 30, 'ECONOMY', '4599.00', 180, 148, 0),
            ('AV-814', 'AV', 'Delhi', 'DEL', 'Bengaluru', 'BLR', 9, 19, 10, 9, 21, 50, 'ECONOMY', '4999.00', 175, 129, 0),
            ('MA-901', 'MA', 'Delhi', 'DEL', 'Jaipur', 'JAI', 4, 9, 0, 4, 10, 0, 'ECONOMY', '2199.00', 120, 98, 0),
        ]
        flights = {}
        for (
            num, acode, orig, ocode, dest, dcode, d_day, d_hr, d_min,
            a_day, a_hr, a_min, cabin, price, total, avail, stops,
        ) in flights_data:
            obj, _ = Flight.objects.update_or_create(
                flight_number=num,
                defaults={
                    'airline': airlines[acode],
                    'origin': orig,
                    'origin_code': ocode,
                    'destination': dest,
                    'destination_code': dcode,
                    'departure_time': make_dt(d_day, d_hr, d_min),
                    'arrival_time': make_dt(a_day, a_hr, a_min),
                    'cabin_class': cabin,
                    'price': Decimal(price),
                    'total_seats': total,
                    'available_seats': avail,
                    'stops': stops,
                    'baggage_allowance': '30 kg check-in + 7 kg cabin' if cabin == 'BUSINESS' else '15 kg check-in + 7 kg cabin',
                    'is_active': True,
                },
            )
            flights[num] = obj

        # 4. Hotels
        hotels_data = [
            ('Azure Cove Resort', 'Goa', '14 Calangute Beach Road, North Goa', 5, '8499.00', 45, 22,
             'Beach Access, Infinity Pool, Spa, Free Wi-Fi, Breakfast Included',
             'Oceanfront luxury resort featuring private cabanas, sunset dining, and direct beach access.', 'ocean'),
            ('Palm Breeze Suites', 'Goa', '88 Baga Lane, North Goa', 4, '4899.00', 60, 34,
             'Pool, Free Wi-Fi, Breakfast Included, Airport Shuttle',
             'Relaxed contemporary boutique hotel steps from cafes, nightlife, and Baga Beach.', 'teal'),
            ('Coastal Drift Inn', 'Goa', '21 Anjuna Market Road, Goa', 3, '2799.00', 35, 19,
             'Free Wi-Fi, Air Conditioning, Terrace Cafe, Scooter Rental',
             'Clean, wallet-friendly coastal stay ideal for backpackers and weekend getaways.', 'sunset'),
            ('Haveli Royal Heritage', 'Jaipur', '7 Palace View Marg, Pink City, Jaipur', 5, '9200.00', 30, 14,
             'Heritage Courtyard, Rooftop Pool, Fine Dining, Spa, Free Wi-Fi',
             'Restored 19th-century sandstone palace blending regal architecture with modern comfort.', 'amber'),
            ('Amber Blossom Hotel', 'Jaipur', '42 MI Road, Jaipur', 4, '4150.00', 50, 29,
             'Free Wi-Fi, Breakfast Included, Gym, City Tour Desk',
             'Centrally located boutique hotel with easy access to Hawa Mahal and Amer Fort.', 'sunset'),
            ('Lotus Garden Stay', 'Jaipur', '19 Bani Park, Jaipur', 3, '2350.00', 40, 25,
             'Free Wi-Fi, Garden Lounge, Parking, Room Service',
             'Quiet family-friendly stay surrounded by lush gardens near Jaipur Junction.', 'emerald'),
            ('Marine Skyline Grand', 'Mumbai', '105 Marine Drive, South Mumbai', 5, '11800.00', 70, 31,
             'Sea View, Executive Lounge, Spa, Pool, Business Center, Free Wi-Fi',
             'Iconic sea-facing hotel tailored for luxury travelers and executive conferences.', 'navy'),
            ('Harbor Urban Stay', 'Mumbai', '12 Bandra Kurla Complex, Mumbai', 4, '6200.00', 80, 44,
             'Business Center, Gym, Free Wi-Fi, Breakfast Included, Airport Transfer',
             'Smart modern business hotel minutes from corporate hubs and dining hotspots.', 'teal'),
            ('Capital Crest Hotel', 'Delhi', '28 Connaught Place, New Delhi', 4, '5400.00', 65, 38,
             'Free Wi-Fi, Conference Rooms, Gym, All-Day Dining, Airport Shuttle',
             'Stylish downtown property connecting you directly to metro, offices, and monuments.', 'navy'),
            ('Desert Mirage Palace', 'Dubai', 'Downtown Boulevard, Dubai', 5, '16500.00', 90, 41,
             'Rooftop Pool, Sky Lounge, Spa, Gym, Free Wi-Fi, Valet Parking',
             'Sleek skyline tower offering panoramic city views and premium hospitality.', 'amber'),
            ('Marina Bayfront Suites', 'Singapore', '55 Marina Link, Singapore', 5, '18200.00', 60, 28,
             'Infinity Pool, Business Lounge, Breakfast Included, Free Wi-Fi, MRT Access',
             'Contemporary waterfront suites ideal for business summits and urban exploration.', 'ocean'),
            ('Gardenia Tech Park Hotel', 'Bengaluru', '9 Outer Ring Road, Bengaluru', 4, '4750.00', 75, 52,
             'High-Speed Wi-Fi, Co-Working Lounge, Gym, Breakfast Included, Coffee Bar',
             'Designed for seamless work trips with ergonomic suites and fast conference spaces.', 'emerald'),
        ]
        hotels = {}
        for name, city, addr, stars, price, total, avail, amenities, desc, theme in hotels_data:
            obj, _ = Hotel.objects.update_or_create(
                name=name,
                city=city,
                defaults={
                    'address': addr,
                    'star_rating': stars,
                    'price_per_night': Decimal(price),
                    'total_rooms': total,
                    'available_rooms': avail,
                    'amenities': amenities,
                    'description': desc,
                    'theme_key': theme,
                    'is_active': True,
                },
            )
            hotels[name] = obj

        # 5. Travel Packages
        packages_data = [
            {
                'title': 'Goa Coastal Escape',
                'destination': 'Goa',
                'category': 'VACATION',
                'duration_days': 4,
                'duration_nights': 3,
                'price_per_person': Decimal('15999.00'),
                'max_travelers': 24,
                'available_slots': 16,
                'theme_key': 'ocean',
                'is_featured': True,
                'overview': 'Unwind along golden Arabian Sea beaches with guided heritage walks, water sports, and sunset cruises.',
                'inclusions': 'Return airport transfers\n3 nights at 4-star beach hotel\nDaily breakfast buffet\nNorth & South Goa guided tour\nMandovi River sunset cruise',
                'days': [
                    (1, 'Arrival & Beachfront Sunset', 'Private transfer from GOI airport, hotel check-in, leisure evening at Calangute & Baga Beach.'),
                    (2, 'North Goa Forts & Water Sports', 'Visit Fort Aguada and Chapora Fort, optional parasailing & jet skiing, beachfront dinner.'),
                    (3, 'Old Goa Heritage & River Cruise', 'Explore Basilica of Bom Jesus, spice plantation lunch, evening Mandovi sunset cruise.'),
                    (4, 'Morning Market & Departure', 'Souvenir shopping at local artisan markets and transfer back to the airport.'),
                ],
            },
            {
                'title': 'Royal Rajasthan Heritage Tour',
                'destination': 'Jaipur',
                'category': 'VACATION',
                'duration_days': 3,
                'duration_nights': 2,
                'price_per_person': Decimal('12499.00'),
                'max_travelers': 20,
                'available_slots': 12,
                'theme_key': 'amber',
                'is_featured': True,
                'overview': 'Step into the grandeur of the Pink City with palace visits, curated Rajasthani dining, and bazaar walks.',
                'inclusions': '2 nights heritage hotel stay\nDaily breakfast & 1 royal dinner\nAC private cab for sightseeing\nLicensed local historian guide\nMonument entry tickets',
                'days': [
                    (1, 'Pink City Welcome', 'Check into heritage stay, stroll past Hawa Mahal, evening cultural show & traditional thali dinner.'),
                    (2, 'Forts & Observatory', 'Morning elephant-free jeep ride to Amer Fort, City Palace, and Jantar Mantar tour.'),
                    (3, 'Bazaars & Departure', 'Guided Johari Bazaar textile walk, rooftop coffee, and afternoon checkout.'),
                ],
            },
            {
                'title': 'Dubai Skyline & Desert Retreat',
                'destination': 'Dubai',
                'category': 'VACATION',
                'duration_days': 5,
                'duration_nights': 4,
                'price_per_person': Decimal('46999.00'),
                'max_travelers': 18,
                'available_slots': 11,
                'theme_key': 'sunset',
                'is_featured': True,
                'overview': 'Combine futuristic skyscrapers, luxury shopping, and a golden dune desert safari in one seamless trip.',
                'inclusions': '4 nights 5-star hotel stay\nDaily breakfast\nReturn airport transfers\nDesert safari with BBQ dinner\nBurj Khalifa 124th floor pass\nMarina Dhow Cruise',
                'days': [
                    (1, 'Arrival & Marina Cruise', 'Transfer to Downtown hotel and evening buffet dinner cruise around Dubai Marina.'),
                    (2, 'City Highlights & Burj Khalifa', 'Dubai Frame photo stop, Old Dubai souks, and sunset deck at Burj Khalifa.'),
                    (3, 'Red Dunes Desert Safari', 'Morning at leisure followed by dune bashing, camel ride, and live desert BBQ dinner.'),
                    (4, 'Palm Jumeirah & Leisure', 'Free day for shopping, beaches, or optional theme park excursion.'),
                    (5, 'Departure', 'Late breakfast, checkout, and private transfer to DXB airport.'),
                ],
            },
            {
                'title': 'Singapore Executive Summit',
                'destination': 'Singapore',
                'category': 'BUSINESS',
                'duration_days': 4,
                'duration_nights': 3,
                'price_per_person': Decimal('52499.00'),
                'max_travelers': 16,
                'available_slots': 10,
                'theme_key': 'navy',
                'is_featured': False,
                'overview': 'Built for corporate teams and solo executives needing central connectivity, meeting lounges, and effortless transfers.',
                'inclusions': '3 nights Marina Bayfront Suites\nExecutive lounge access & breakfast\nChangi Airport VIP chauffeur\n2 half-day boardroom bookings\nGardens by the Bay evening pass',
                'days': [
                    (1, 'Fast-Track Arrival & Briefing', 'VIP airport pickup, hotel check-in, and welcome networking reception.'),
                    (2, 'Conference & Innovation District', 'Full-day private boardroom session with catering and evening Marina Bay walk.'),
                    (3, 'Partner Visits & Cloud Forest', 'Dedicated cab for client meetings followed by Gardens by the Bay evening pass.'),
                    (4, 'Checkout & Departure', 'Express checkout, baggage storage if needed, and private Changi transfer.'),
                ],
            },
            {
                'title': 'Mumbai Corporate Connect',
                'destination': 'Mumbai',
                'category': 'BUSINESS',
                'duration_days': 3,
                'duration_nights': 2,
                'price_per_person': Decimal('14999.00'),
                'max_travelers': 30,
                'available_slots': 21,
                'theme_key': 'teal',
                'is_featured': False,
                'overview': 'Streamlined work-trip package near Bandra Kurla Complex with high-speed workspace and airport chauffeur.',
                'inclusions': '2 nights BKC 4-star business hotel\nHigh-speed Wi-Fi & meeting pod credits\nDaily breakfast & working lunch\nChauffeur-driven airport transfers\n24/7 concierge support',
                'days': [
                    (1, 'Check-in & Client Prep', 'Airport pickup, express check-in, and complimentary meeting pod setup.'),
                    (2, 'Business Day & Marine Drive', 'Dedicated city cab for BKC/Nariman Point meetings and relaxed evening at Marine Drive.'),
                    (3, 'Wrap-up & Return', 'Morning breakfast briefing, checkout, and direct airport drop.'),
                ],
            },
            {
                'title': 'Bengaluru Weekend Recharge',
                'destination': 'Bengaluru',
                'category': 'VACATION',
                'duration_days': 3,
                'duration_nights': 2,
                'price_per_person': Decimal('9499.00'),
                'max_travelers': 22,
                'available_slots': 18,
                'theme_key': 'emerald',
                'is_featured': False,
                'overview': 'Explore lush botanical gardens, artisan coffee trails, and vibrant culinary neighborhoods.',
                'inclusions': '2 nights boutique hotel stay\nDaily breakfast\nGuided Cubbon Park & Lalbagh tour\nSpecialty coffee tasting session\nLocal cab transfers',
                'days': [
                    (1, 'City Greens & Craft Cafes', 'Check-in, stroll through Cubbon Park, and evening artisan coffee tasting.'),
                    (2, 'Palaces & Botanical Gardens', 'Morning Lalbagh tour, Bangalore Palace visit, and Indiranagar dinner trail.'),
                    (3, 'Leisure Morning & Departure', 'Relaxed breakfast, local bookshop browse, and checkout.'),
                ],
            },
        ]

        packages = {}
        for pdata in packages_data:
            days = pdata.pop('days')
            pkg, _ = TravelPackage.objects.update_or_create(
                title=pdata['title'],
                defaults=pdata,
            )
            packages[pkg.title] = pkg
            for day_num, dtitle, dact in days:
                PackageDay.objects.update_or_create(
                    package=pkg,
                    day_number=day_num,
                    defaults={'title': dtitle, 'activities': dact},
                )

        # 6. Sample Bookings & Itinerary for demo_user (only if none exist yet)
        if not Booking.objects.filter(user=demo_user).exists():
            sample_flight = flights['SW-204']
            Booking.objects.create(
                reference_code='VH-DEMO01',
                user=demo_user,
                booking_type=Booking.BookingType.FLIGHT,
                flight=sample_flight,
                travel_date=sample_flight.departure_time.date(),
                quantity=2,
                unit_price=sample_flight.price,
                total_price=sample_flight.price * 2,
                status=Booking.Status.CONFIRMED,
                special_requests='Window seats preferred',
            )
            sample_hotel = hotels['Palm Breeze Suites']
            ci = today + timedelta(days=5)
            co = today + timedelta(days=8)
            Booking.objects.create(
                reference_code='VH-DEMO02',
                user=demo_user,
                booking_type=Booking.BookingType.HOTEL,
                hotel=sample_hotel,
                check_in_date=ci,
                check_out_date=co,
                quantity=1,
                unit_price=sample_hotel.price_per_night,
                total_price=sample_hotel.price_per_night * 3,
                status=Booking.Status.PENDING,
                special_requests='Early check-in if available',
            )

        if not Itinerary.objects.filter(user=demo_user).exists():
            sample_itin = Itinerary.objects.create(
                user=demo_user,
                title='Goa Beach Weekend',
                destination='Goa',
                start_date=today + timedelta(days=5),
                end_date=today + timedelta(days=8),
                notes='Relaxing 4-day getaway with flights and beach stay confirmed.',
            )
            fb = Booking.objects.filter(user=demo_user, reference_code='VH-DEMO01').first()
            hb = Booking.objects.filter(user=demo_user, reference_code='VH-DEMO02').first()
            ItineraryItem.objects.create(
                itinerary=sample_itin,
                day_number=1,
                item_type=ItineraryItem.ItemType.FLIGHT,
                title='Flight SW-204: Delhi → Goa',
                location='DEL → GOI Airport',
                start_time=time(10, 15),
                notes='Arrive at airport 2 hours before departure.',
                booking=fb,
                flight=flights['SW-204'],
            )
            ItineraryItem.objects.create(
                itinerary=sample_itin,
                day_number=1,
                item_type=ItineraryItem.ItemType.HOTEL,
                title='Check-in: Palm Breeze Suites',
                location='88 Baga Lane, North Goa',
                start_time=time(14, 0),
                notes='Ref: VH-DEMO02',
                booking=hb,
                hotel=hotels['Palm Breeze Suites'],
            )
            ItineraryItem.objects.create(
                itinerary=sample_itin,
                day_number=2,
                item_type=ItineraryItem.ItemType.ACTIVITY,
                title='Fort Aguada & Sunset Beach Walk',
                location='Sinquerim & Calangute Beach',
                start_time=time(16, 30),
                notes='Carry sunscreen and camera.',
            )

        self.stdout.write(self.style.SUCCESS('MY TRIP seed data populated successfully!'))
        self.stdout.write(self.style.SUCCESS('--------------------------------------------------'))
        self.stdout.write(f'Airlines: {Airline.objects.count()} | Flights: {Flight.objects.count()} | Hotels: {Hotel.objects.count()} | Packages: {TravelPackage.objects.count()}')
        self.stdout.write(self.style.WARNING('Demo Admin Login -> username: admin      | password: Admin@12345'))
        self.stdout.write(self.style.WARNING('Demo User Login  -> username: demo_user  | password: Demo@12345'))
        self.stdout.write(self.style.SUCCESS('--------------------------------------------------'))
