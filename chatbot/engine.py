"""
Rule-based travel assistant engine that queries live SQLite records
(flights, hotels, travel packages, and the authenticated user's bookings)
with zero external paid APIs required.
"""

import re
from decimal import Decimal

from django.db.models import Q
from django.urls import reverse
from django.utils import timezone

from bookings.models import Booking
from core.models import Flight, Hotel, TravelPackage

DEFAULT_QUICK_REPLIES = [
    'Flights from Delhi to Goa',
    'Hotels in Jaipur',
    'Vacation packages',
    'How to cancel a booking?',
]


def _extract_known_cities():
    flight_origins = set(Flight.objects.filter(is_active=True).values_list('origin', flat=True))
    flight_dests = set(Flight.objects.filter(is_active=True).values_list('destination', flat=True))
    hotel_cities = set(Hotel.objects.filter(is_active=True).values_list('city', flat=True))
    pkg_dests = set(TravelPackage.objects.filter(is_active=True).values_list('destination', flat=True))
    return sorted(flight_origins | flight_dests | hotel_cities | pkg_dests, key=len, reverse=True)


def _extract_max_price(text: str):
    m = re.search(r'(?:under|below|less than|max|budget)\s*(?:rs\.?|inr|₹|\$)?\s*(\d[\d,]*)', text)
    if m:
        return Decimal(m.group(1).replace(',', ''))
    return None


def _extract_stars(text: str):
    m = re.search(r'([1-5])\s*(?:\+|plus)?\s*[- ]?star', text)
    if m:
        return int(m.group(1))
    return None


def process_message(raw_message: str, user=None) -> dict:
    message = (raw_message or '').strip()
    if not message:
        return {
            'reply': 'Hi! Ask me about flights, hotels, travel packages, itineraries, or your bookings.',
            'cards': [],
            'quick_replies': DEFAULT_QUICK_REPLIES,
        }

    text = message.lower()
    cities = _extract_known_cities()
    matched_cities = [c for c in cities if re.search(r'\b' + re.escape(c.lower()) + r'\b', text)]

    # Greetings
    if re.search(r'^(hi|hello|hey|good morning|good evening|namaste)\b', text) and len(text.split()) <= 4:
        return {
            'reply': (
                'Hello! I am the MY TRIP Travel Assistant. I can compare live flights and hotels, '
                'recommend vacation or business packages, check your bookings, or answer FAQs.'
            ),
            'cards': [],
            'quick_replies': DEFAULT_QUICK_REPLIES,
        }

    # Authenticated user's bookings
    if any(kw in text for kw in ('my booking', 'my bookings', 'my trip', 'booking status', 'my reservation')):
        if not (user and user.is_authenticated):
            return {
                'reply': 'Please sign in to view your live booking statuses and history.',
                'cards': [{
                    'title': 'Sign In to MY TRIP',
                    'subtitle': 'Access bookings, receipts, and itineraries',
                    'badge': 'Account',
                    'url': reverse('accounts:login'),
                }],
                'quick_replies': ['Flights from Delhi to Goa', 'Hotels in Goa', 'How to register?'],
            }
        recent = list(Booking.objects.filter(user=user).select_related('flight', 'hotel', 'package')[:4])
        if not recent:
            return {
                'reply': 'You do not have any bookings yet. Browse flights, hotels, or packages to start planning!',
                'cards': [
                    {'title': 'Browse Flights', 'subtitle': 'Compare fares & airlines', 'badge': 'Flights', 'url': reverse('core:flight_list')},
                    {'title': 'Browse Hotels', 'subtitle': 'Filter by city & star rating', 'badge': 'Hotels', 'url': reverse('core:hotel_list')},
                ],
                'quick_replies': DEFAULT_QUICK_REPLIES,
            }
        cards = [{
            'title': f'{b.reference_code} • {b.item_title}',
            'subtitle': f'{b.date_summary} • ₹{b.total_price:,.0f}',
            'badge': b.get_status_display(),
            'url': reverse('bookings:booking_detail', args=[b.pk]),
        } for b in recent]
        return {
            'reply': f'Here are your {len(cards)} most recent booking(s) directly from our database:',
            'cards': cards,
            'quick_replies': ['Plan an itinerary', 'How to cancel a booking?', 'Vacation packages'],
        }

    # Cancellation FAQ
    if 'cancel' in text or 'refund' in text:
        return {
            'reply': (
                'To cancel a booking, open My Bookings, select the reservation, and click "Cancel Booking". '
                'Status updates immediately for both you and the Admin dashboard, and seats/rooms are released right away.'
            ),
            'cards': [{
                'title': 'Go to My Bookings',
                'subtitle': 'View history or cancel eligible reservations',
                'badge': 'Bookings',
                'url': reverse('bookings:booking_history'),
            }],
            'quick_replies': ['My bookings', 'How to plan an itinerary?', 'Flights from Delhi to Goa'],
        }

    # Itinerary FAQ
    if any(kw in text for kw in ('itinerary', 'day by day', 'day-by-day', 'plan my trip', 'planner')):
        return {
            'reply': (
                'Use the Itinerary Planner to organize your entire trip day by day. Create a trip with start/end dates, '
                'then add booked flights, hotels, saved options, or custom sightseeing activities to any day.'
            ),
            'cards': [{
                'title': 'Open Itinerary Planner',
                'subtitle': 'Build and manage day-by-day schedules',
                'badge': 'Planner',
                'url': reverse('bookings:itinerary_list'),
            }],
            'quick_replies': ['My bookings', 'Goa packages', 'Hotels in Goa'],
        }

    # Registration / Login / Admin role FAQ
    if any(kw in text for kw in ('register', 'sign up', 'signup', 'create account', 'admin')):
        if 'admin' in text:
            return {
                'reply': (
                    'Administrators sign in using staff credentials to access the custom Admin Dashboard '
                    'and Django Admin for managing users, confirming/cancelling bookings, and editing flights, hotels, and packages.'
                ),
                'cards': [{
                    'title': 'Sign In',
                    'subtitle': 'Role-based redirect for Users & Admins',
                    'badge': 'Auth',
                    'url': reverse('accounts:login'),
                }],
                'quick_replies': DEFAULT_QUICK_REPLIES,
            }
        return {
            'reply': 'Creating an account takes under a minute — just provide your name, email, and password.',
            'cards': [{
                'title': 'Create Account',
                'subtitle': 'Book trips and save personalized itineraries',
                'badge': 'Sign Up',
                'url': reverse('accounts:register'),
            }],
            'quick_replies': ['Flights from Delhi to Goa', 'Hotels in Jaipur', 'Vacation packages'],
        }

    # Travel Packages search
    if any(kw in text for kw in ('package', 'packages', 'tour', 'vacation', 'holiday', 'business trip', 'work trip')):
        qs = TravelPackage.objects.filter(is_active=True)
        if 'business' in text or 'work' in text or 'corporate' in text:
            qs = qs.filter(category=TravelPackage.Category.BUSINESS)
            label = 'business'
        elif 'vacation' in text or 'holiday' in text or 'leisure' in text:
            qs = qs.filter(category=TravelPackage.Category.VACATION)
            label = 'vacation'
        else:
            label = 'travel'
        if matched_cities:
            q_obj = Q()
            for city in matched_cities:
                q_obj |= Q(destination__icontains=city) | Q(title__icontains=city)
            qs = qs.filter(q_obj)
        max_price = _extract_max_price(text)
        if max_price is not None:
            qs = qs.filter(price_per_person__lte=max_price)
        results = list(qs.order_by('price_per_person')[:4])
        if results:
            cards = [{
                'title': p.title,
                'subtitle': f'{p.destination} • {p.duration_label} • ₹{p.price_per_person:,.0f}/person',
                'badge': p.get_category_display(),
                'url': reverse('core:package_detail', args=[p.pk]),
            } for p in results]
            return {
                'reply': f'I found {len(cards)} curated {label} package(s) matching your request:',
                'cards': cards,
                'quick_replies': ['Business packages', 'Flights from Delhi to Goa', 'Open Itinerary Planner'],
            }
        return {
            'reply': 'I could not find a package matching those exact filters, so browse our full collection here:',
            'cards': [{
                'title': 'All Travel Packages',
                'subtitle': 'Explore vacation & business itineraries',
                'badge': 'Catalog',
                'url': reverse('core:package_list'),
            }],
            'quick_replies': ['Vacation packages', 'Business packages', 'Hotels in Jaipur'],
        }

    # Flights search
    if any(kw in text for kw in ('flight', 'flights', 'fly', 'airline', 'airfare', 'cheapest')):
        qs = Flight.objects.filter(is_active=True, available_seats__gt=0).select_related('airline')
        from_to = re.search(r'from\s+([a-zA-Z\s]+?)\s+to\s+([a-zA-Z]+)', message, flags=re.IGNORECASE)
        if from_to:
            origin_q = from_to.group(1).strip()
            dest_q = from_to.group(2).strip()
            qs = qs.filter(origin__icontains=origin_q, destination__icontains=dest_q)
        elif re.search(r'\bto\s+([a-zA-Z]+)', text) and matched_cities:
            qs = qs.filter(destination__icontains=matched_cities[0])
        elif len(matched_cities) >= 2:
            qs = qs.filter(
                Q(origin__iexact=matched_cities[0], destination__iexact=matched_cities[1])
                | Q(origin__iexact=matched_cities[1], destination__iexact=matched_cities[0])
            )
        elif len(matched_cities) == 1:
            city = matched_cities[0]
            qs = qs.filter(Q(origin__icontains=city) | Q(destination__icontains=city))

        max_price = _extract_max_price(text)
        if max_price is not None:
            qs = qs.filter(price__lte=max_price)

        results = list(qs.order_by('price', 'departure_time')[:4])
        if results:
            cards = [{
                'title': f'{f.flight_number}: {f.origin} → {f.destination}',
                'subtitle': f'{f.airline.name} • {timezone.localtime(f.departure_time):%d %b %H:%M} • {f.duration_display} • ₹{f.price:,.0f}',
                'badge': f.get_cabin_class_display(),
                'url': reverse('core:flight_detail', args=[f.pk]),
            } for f in results]
            return {
                'reply': f'Here are the lowest-priced available flights ({len(cards)} shown, sorted by price):',
                'cards': cards,
                'quick_replies': ['Hotels in Goa', 'Vacation packages', 'My bookings'],
            }
        return {
            'reply': 'No flights matched that exact query. Try comparing all active routes on our Flights page.',
            'cards': [{
                'title': 'Search & Compare Flights',
                'subtitle': 'Filter by origin, destination, date & airline',
                'badge': 'Flights',
                'url': reverse('core:flight_list'),
            }],
            'quick_replies': ['Flights from Delhi to Goa', 'Flights from Delhi to Mumbai', 'Hotels in Jaipur'],
        }

    # Hotels search
    if any(kw in text for kw in ('hotel', 'hotels', 'stay', 'resort', 'room', 'accommodation', 'star')):
        qs = Hotel.objects.filter(is_active=True, available_rooms__gt=0)
        if matched_cities:
            q_obj = Q()
            for city in matched_cities:
                q_obj |= Q(city__icontains=city)
            qs = qs.filter(q_obj)
        stars = _extract_stars(text)
        if stars:
            qs = qs.filter(star_rating__gte=stars)
        max_price = _extract_max_price(text)
        if max_price is not None:
            qs = qs.filter(price_per_night__lte=max_price)

        results = list(qs.order_by('price_per_night', '-star_rating')[:4])
        if results:
            cards = [{
                'title': f'{h.name} ({h.star_rating}★)',
                'subtitle': f'{h.city} • ₹{h.price_per_night:,.0f}/night • {h.available_rooms} rooms left',
                'badge': f'{h.star_rating} Star',
                'url': reverse('core:hotel_detail', args=[h.pk]),
            } for h in results]
            return {
                'reply': f'Here are {len(cards)} great hotel option(s), sorted from lowest nightly rate:',
                'cards': cards,
                'quick_replies': ['Flights from Delhi to Goa', 'Vacation packages', 'How to plan an itinerary?'],
            }
        return {
            'reply': 'No hotels matched those filters. Explore all cities and nightly rates below.',
            'cards': [{
                'title': 'Browse & Compare Hotels',
                'subtitle': 'Filter by city, price range & star rating',
                'badge': 'Hotels',
                'url': reverse('core:hotel_list'),
            }],
            'quick_replies': ['Hotels in Goa', '5 star hotels', 'Business packages'],
        }

    # Help / FAQ fallback
    if any(kw in text for kw in ('help', 'faq', 'what can you do', 'menu', 'features')):
        return {
            'reply': (
                'I can help you with:\n'
                '• Searching & comparing live flights\n'
                '• Finding hotels by city, stars, or price\n'
                '• Discovering vacation & business packages\n'
                '• Checking your bookings & cancellation steps\n'
                '• Guiding you to the day-by-day Itinerary Planner'
            ),
            'cards': [
                {'title': 'Compare Flights', 'subtitle': 'Live routes sorted by price', 'badge': 'Flights', 'url': reverse('core:flight_list')},
                {'title': 'Compare Hotels', 'subtitle': 'Nightly rates & star ratings', 'badge': 'Hotels', 'url': reverse('core:hotel_list')},
                {'title': 'Travel Packages', 'subtitle': 'Vacation & business bundles', 'badge': 'Packages', 'url': reverse('core:package_list')},
            ],
            'quick_replies': DEFAULT_QUICK_REPLIES,
        }

    # Destination-only shortcut
    if matched_cities:
        city = matched_cities[0]
        return {
            'reply': f'Looking for trips to {city}? Jump straight to live flights, hotels, or packages:',
            'cards': [
                {'title': f'Flights to {city}', 'subtitle': 'Compare airlines & fares', 'badge': 'Flights', 'url': f"{reverse('core:flight_list')}?destination={city}"},
                {'title': f'Hotels in {city}', 'subtitle': 'Compare nightly rates', 'badge': 'Hotels', 'url': f"{reverse('core:hotel_list')}?city={city}"},
                {'title': f'{city} Packages', 'subtitle': 'All-in-one itineraries', 'badge': 'Packages', 'url': f"{reverse('core:package_list')}?destination={city}"},
            ],
            'quick_replies': ['Vacation packages', 'Business packages', 'My bookings'],
        }

    return {
        'reply': (
            "I didn't quite catch that, but I can search flights, hotels, and packages or answer booking FAQs. "
            'Try one of the quick options below!'
        ),
        'cards': [],
        'quick_replies': DEFAULT_QUICK_REPLIES,
    }
