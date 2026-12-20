from django.core.paginator import Paginator
from django.db.models import Min
from django.shortcuts import get_object_or_404, render

from .forms import FlightSearchForm, HotelSearchForm, PackageSearchForm
from .models import Airline, Flight, Hotel, TravelPackage


def home(request):
    featured_packages = TravelPackage.objects.filter(is_active=True, is_featured=True)[:3]
    if not featured_packages:
        featured_packages = TravelPackage.objects.filter(is_active=True)[:3]

    top_hotels = Hotel.objects.filter(is_active=True).order_by('-star_rating', 'price_per_night')[:4]
    deal_flights = (
        Flight.objects.filter(is_active=True, available_seats__gt=0)
        .select_related('airline')
        .order_by('price')[:4]
    )

    stats = {
        'flight_count': Flight.objects.filter(is_active=True).count(),
        'hotel_count': Hotel.objects.filter(is_active=True).count(),
        'package_count': TravelPackage.objects.filter(is_active=True).count(),
        'airline_count': Airline.objects.count(),
        'min_flight_price': Flight.objects.filter(is_active=True).aggregate(m=Min('price'))['m'],
        'min_hotel_price': Hotel.objects.filter(is_active=True).aggregate(m=Min('price_per_night'))['m'],
    }

    origin_cities = sorted(set(Flight.objects.filter(is_active=True).values_list('origin', flat=True)))
    dest_cities = sorted(set(Flight.objects.filter(is_active=True).values_list('destination', flat=True)))
    hotel_cities = sorted(set(Hotel.objects.filter(is_active=True).values_list('city', flat=True)))

    return render(request, 'core/home.html', {
        'featured_packages': featured_packages,
        'top_hotels': top_hotels,
        'deal_flights': deal_flights,
        'stats': stats,
        'origin_cities': origin_cities,
        'dest_cities': dest_cities,
        'hotel_cities': hotel_cities,
    })


def flight_list(request):
    form = FlightSearchForm(request.GET or None)
    qs = Flight.objects.filter(is_active=True).select_related('airline')

    sort_key = 'price_asc'
    if form.is_valid():
        data = form.cleaned_data
        if data.get('origin'):
            qs = qs.filter(origin__icontains=data['origin'].strip())
        if data.get('destination'):
            qs = qs.filter(destination__icontains=data['destination'].strip())
        if data.get('departure_date'):
            qs = qs.filter(departure_time__date=data['departure_date'])
        if data.get('airline'):
            qs = qs.filter(airline=data['airline'])
        if data.get('cabin_class'):
            qs = qs.filter(cabin_class=data['cabin_class'])
        sort_key = data.get('sort') or 'price_asc'

    flights_all = list(qs)
    if sort_key == 'price_desc':
        flights_all.sort(key=lambda f: (-f.price, f.departure_time))
    elif sort_key == 'departure_asc':
        flights_all.sort(key=lambda f: (f.departure_time, f.price))
    elif sort_key == 'duration_asc':
        flights_all.sort(key=lambda f: (f.duration_minutes, f.price))
    else:
        flights_all.sort(key=lambda f: (f.price, f.departure_time))

    cheapest_id = min(flights_all, key=lambda f: f.price).id if flights_all else None
    fastest_id = min(flights_all, key=lambda f: f.duration_minutes).id if flights_all else None
    comparison_flights = sorted(flights_all, key=lambda f: f.price)[:3]

    paginator = Paginator(flights_all, 8)
    page_obj = paginator.get_page(request.GET.get('page'))

    origin_cities = sorted(set(Flight.objects.filter(is_active=True).values_list('origin', flat=True)))
    dest_cities = sorted(set(Flight.objects.filter(is_active=True).values_list('destination', flat=True)))

    query_params = request.GET.copy()
    query_params.pop('page', None)

    return render(request, 'core/flight_list.html', {
        'form': form,
        'page_obj': page_obj,
        'total_results': len(flights_all),
        'cheapest_id': cheapest_id,
        'fastest_id': fastest_id,
        'comparison_flights': comparison_flights,
        'origin_cities': origin_cities,
        'dest_cities': dest_cities,
        'query_string': query_params.urlencode(),
    })


def flight_detail(request, pk):
    flight = get_object_or_404(Flight.objects.select_related('airline'), pk=pk, is_active=True)
    alternatives = (
        Flight.objects.filter(
            is_active=True,
            origin__iexact=flight.origin,
            destination__iexact=flight.destination,
        )
        .exclude(pk=flight.pk)
        .select_related('airline')
        .order_by('price')[:3]
    )
    user_itineraries = request.user.itineraries.all() if request.user.is_authenticated else []
    return render(request, 'core/flight_detail.html', {
        'flight': flight,
        'alternatives': alternatives,
        'user_itineraries': user_itineraries,
    })


def hotel_list(request):
    form = HotelSearchForm(request.GET or None)
    qs = Hotel.objects.filter(is_active=True)

    sort_key = 'price_asc'
    if form.is_valid():
        data = form.cleaned_data
        if data.get('city'):
            qs = qs.filter(city__icontains=data['city'].strip())
        if data.get('min_price') is not None:
            qs = qs.filter(price_per_night__gte=data['min_price'])
        if data.get('max_price') is not None:
            qs = qs.filter(price_per_night__lte=data['max_price'])
        if data.get('star_rating'):
            min_stars = int(data['star_rating'])
            qs = qs.filter(star_rating__gte=min_stars)
        sort_key = data.get('sort') or 'price_asc'

    order_map = {
        'price_asc': ('price_per_night', '-star_rating', 'name'),
        'price_desc': ('-price_per_night', '-star_rating', 'name'),
        'rating_desc': ('-star_rating', 'price_per_night', 'name'),
        'name_asc': ('name', 'price_per_night'),
    }
    qs = qs.order_by(*order_map.get(sort_key, ('price_per_night',)))
    hotels_all = list(qs)

    best_value_id = (
        min(hotels_all, key=lambda h: float(h.price_per_night) / max(h.star_rating, 1)).id
        if hotels_all else None
    )
    lowest_rate_id = min(hotels_all, key=lambda h: h.price_per_night).id if hotels_all else None
    comparison_hotels = sorted(hotels_all, key=lambda h: h.price_per_night)[:3]

    paginator = Paginator(hotels_all, 9)
    page_obj = paginator.get_page(request.GET.get('page'))
    hotel_cities = sorted(set(Hotel.objects.filter(is_active=True).values_list('city', flat=True)))

    query_params = request.GET.copy()
    query_params.pop('page', None)

    return render(request, 'core/hotel_list.html', {
        'form': form,
        'page_obj': page_obj,
        'total_results': len(hotels_all),
        'best_value_id': best_value_id,
        'lowest_rate_id': lowest_rate_id,
        'comparison_hotels': comparison_hotels,
        'hotel_cities': hotel_cities,
        'query_string': query_params.urlencode(),
    })


def hotel_detail(request, pk):
    hotel = get_object_or_404(Hotel, pk=pk, is_active=True)
    nearby = (
        Hotel.objects.filter(is_active=True, city__iexact=hotel.city)
        .exclude(pk=hotel.pk)
        .order_by('price_per_night')[:3]
    )
    user_itineraries = request.user.itineraries.all() if request.user.is_authenticated else []
    return render(request, 'core/hotel_detail.html', {
        'hotel': hotel,
        'nearby': nearby,
        'user_itineraries': user_itineraries,
    })


def package_list(request):
    form = PackageSearchForm(request.GET or None)
    qs = TravelPackage.objects.filter(is_active=True).prefetch_related('days')

    sort_key = 'price_asc'
    if form.is_valid():
        data = form.cleaned_data
        if data.get('destination'):
            dest = data['destination'].strip()
            qs = qs.filter(destination__icontains=dest) | qs.filter(title__icontains=dest)
        if data.get('category'):
            qs = qs.filter(category=data['category'])
        if data.get('max_price') is not None:
            qs = qs.filter(price_per_person__lte=data['max_price'])
        sort_key = data.get('sort') or 'price_asc'

    order_map = {
        'price_asc': ('price_per_person', 'duration_days'),
        'price_desc': ('-price_per_person', 'duration_days'),
        'duration_asc': ('duration_days', 'price_per_person'),
        'duration_desc': ('-duration_days', 'price_per_person'),
    }
    qs = qs.order_by(*order_map.get(sort_key, ('price_per_person',)))
    paginator = Paginator(qs, 9)
    page_obj = paginator.get_page(request.GET.get('page'))

    query_params = request.GET.copy()
    query_params.pop('page', None)

    return render(request, 'core/package_list.html', {
        'form': form,
        'page_obj': page_obj,
        'total_results': qs.count(),
        'query_string': query_params.urlencode(),
    })


def package_detail(request, pk):
    package = get_object_or_404(
        TravelPackage.objects.prefetch_related('days'),
        pk=pk,
        is_active=True,
    )
    related = (
        TravelPackage.objects.filter(is_active=True, category=package.category)
        .exclude(pk=package.pk)[:3]
    )
    user_itineraries = request.user.itineraries.all() if request.user.is_authenticated else []
    return render(request, 'core/package_detail.html', {
        'package': package,
        'related': related,
        'user_itineraries': user_itineraries,
    })
