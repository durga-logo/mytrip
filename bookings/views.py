from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from core.models import Flight, Hotel, TravelPackage
from .forms import (
    FlightBookingForm,
    HotelBookingForm,
    ItineraryForm,
    ItineraryItemForm,
    PackageBookingForm,
)
from .models import Booking, Itinerary, ItineraryItem
from .services import (
    cancel_booking,
    create_flight_booking,
    create_hotel_booking,
    create_package_booking,
)


@login_required
def book_flight(request, flight_id):
    flight = get_object_or_404(Flight.objects.select_related('airline'), pk=flight_id, is_active=True)
    form = FlightBookingForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        try:
            booking = create_flight_booking(
                user=request.user,
                flight_id=flight.pk,
                passengers=form.cleaned_data['passengers'],
                special_requests=form.cleaned_data['special_requests'],
            )
            messages.success(request, f'Flight booking {booking.reference_code} created! Status: Pending confirmation.')
            return redirect('bookings:booking_detail', pk=booking.pk)
        except ValidationError as exc:
            form.add_error(None, exc.messages[0] if hasattr(exc, 'messages') else str(exc))

    return render(request, 'bookings/book_flight.html', {'flight': flight, 'form': form})


@login_required
def book_hotel(request, hotel_id):
    hotel = get_object_or_404(Hotel, pk=hotel_id, is_active=True)
    form = HotelBookingForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        try:
            booking = create_hotel_booking(
                user=request.user,
                hotel_id=hotel.pk,
                check_in_date=form.cleaned_data['check_in_date'],
                check_out_date=form.cleaned_data['check_out_date'],
                rooms=form.cleaned_data['rooms'],
                special_requests=form.cleaned_data['special_requests'],
            )
            messages.success(request, f'Hotel booking {booking.reference_code} created! Status: Pending confirmation.')
            return redirect('bookings:booking_detail', pk=booking.pk)
        except ValidationError as exc:
            form.add_error(None, exc.messages[0] if hasattr(exc, 'messages') else str(exc))

    return render(request, 'bookings/book_hotel.html', {'hotel': hotel, 'form': form})


@login_required
def book_package(request, package_id):
    package = get_object_or_404(TravelPackage.objects.prefetch_related('days'), pk=package_id, is_active=True)
    form = PackageBookingForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        try:
            booking = create_package_booking(
                user=request.user,
                package_id=package.pk,
                travel_date=form.cleaned_data['travel_date'],
                travelers=form.cleaned_data['travelers'],
                special_requests=form.cleaned_data['special_requests'],
            )
            messages.success(request, f'Package booking {booking.reference_code} created! Status: Pending confirmation.')
            return redirect('bookings:booking_detail', pk=booking.pk)
        except ValidationError as exc:
            form.add_error(None, exc.messages[0] if hasattr(exc, 'messages') else str(exc))

    return render(request, 'bookings/book_package.html', {'package': package, 'form': form})


@login_required
def booking_history(request):
    type_filter = request.GET.get('type', '').strip()
    status_filter = request.GET.get('status', '').strip()

    qs = Booking.objects.filter(user=request.user).select_related('flight__airline', 'hotel', 'package')
    if type_filter in Booking.BookingType.values:
        qs = qs.filter(booking_type=type_filter)
    if status_filter in Booking.Status.values:
        qs = qs.filter(status=status_filter)

    return render(request, 'bookings/booking_history.html', {
        'bookings': qs,
        'type_filter': type_filter,
        'status_filter': status_filter,
        'type_choices': Booking.BookingType.choices,
        'status_choices': Booking.Status.choices,
    })


@login_required
def booking_detail(request, pk):
    qs = Booking.objects.select_related('flight__airline', 'hotel', 'package', 'user')
    if request.user.is_staff or request.user.is_superuser:
        booking = get_object_or_404(qs, pk=pk)
    else:
        booking = get_object_or_404(qs, pk=pk, user=request.user)

    user_itineraries = Itinerary.objects.filter(user=request.user)
    return render(request, 'bookings/booking_detail.html', {
        'booking': booking,
        'user_itineraries': user_itineraries,
    })


@login_required
@require_POST
def cancel_user_booking(request, pk):
    booking = get_object_or_404(Booking, pk=pk, user=request.user)
    if booking.status == Booking.Status.CANCELLED:
        messages.info(request, f'Booking {booking.reference_code} is already cancelled.')
    else:
        cancel_booking(booking)
        messages.warning(request, f'Booking {booking.reference_code} has been cancelled and seats/rooms released.')
    return redirect('bookings:booking_detail', pk=booking.pk)


# ---------------- Itinerary Planner ---------------- #

@login_required
def itinerary_list(request):
    itineraries = Itinerary.objects.filter(user=request.user).prefetch_related('items')
    form = ItineraryForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        itinerary = form.save(commit=False)
        itinerary.user = request.user
        itinerary.save()
        messages.success(request, f'Itinerary "{itinerary.title}" created!')
        return redirect('bookings:itinerary_detail', pk=itinerary.pk)

    return render(request, 'bookings/itinerary_list.html', {
        'itineraries': itineraries,
        'form': form,
    })


@login_required
def itinerary_detail(request, pk):
    itinerary = get_object_or_404(Itinerary, pk=pk, user=request.user)
    items = list(
        itinerary.items.select_related('booking', 'flight', 'hotel', 'package')
    )
    items_by_day = {day: [] for day in range(1, itinerary.total_days + 1)}
    for item in items:
        bucket = items_by_day.setdefault(item.day_number, [])
        bucket.append(item)

    days = []
    for day_num in range(1, itinerary.total_days + 1):
        days.append({
            'number': day_num,
            'date': itinerary.start_date + timedelta(days=day_num - 1),
            'items': items_by_day.get(day_num, []),
        })

    item_form = ItineraryItemForm(user=request.user, itinerary=itinerary, initial={'day_number': 1})
    active_bookings = Booking.objects.filter(user=request.user).exclude(status=Booking.Status.CANCELLED)

    return render(request, 'bookings/itinerary_detail.html', {
        'itinerary': itinerary,
        'days': days,
        'item_form': item_form,
        'active_bookings': active_bookings,
        'total_items': len(items),
    })


@login_required
def itinerary_edit(request, pk):
    itinerary = get_object_or_404(Itinerary, pk=pk, user=request.user)
    form = ItineraryForm(request.POST or None, instance=itinerary)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'Updated "{itinerary.title}".')
        return redirect('bookings:itinerary_detail', pk=itinerary.pk)
    return render(request, 'bookings/itinerary_edit.html', {'itinerary': itinerary, 'form': form})


@login_required
@require_POST
def itinerary_delete(request, pk):
    itinerary = get_object_or_404(Itinerary, pk=pk, user=request.user)
    title = itinerary.title
    itinerary.delete()
    messages.info(request, f'Deleted itinerary "{title}".')
    return redirect('bookings:itinerary_list')


@login_required
@require_POST
def itinerary_add_item(request, pk):
    itinerary = get_object_or_404(Itinerary, pk=pk, user=request.user)
    form = ItineraryItemForm(request.POST, user=request.user, itinerary=itinerary)
    if form.is_valid():
        item = form.save(commit=False)
        item.itinerary = itinerary
        if item.booking:
            item.flight = item.booking.flight
            item.hotel = item.booking.hotel
            item.package = item.booking.package
        item.save()
        messages.success(request, f'Added "{item.title}" to Day {item.day_number}.')
    else:
        first_err = next(iter(form.errors.values()))[0] if form.errors else 'Could not add item.'
        messages.error(request, first_err)
    return redirect('bookings:itinerary_detail', pk=itinerary.pk)


@login_required
@require_POST
def itinerary_remove_item(request, pk, item_id):
    itinerary = get_object_or_404(Itinerary, pk=pk, user=request.user)
    item = get_object_or_404(ItineraryItem, pk=item_id, itinerary=itinerary)
    item.delete()
    messages.info(request, 'Removed item from itinerary.')
    return redirect('bookings:itinerary_detail', pk=itinerary.pk)


@login_required
@require_POST
def add_to_itinerary(request):
    """Quick-attach a Booking, Flight, Hotel, or Package to a chosen user itinerary."""
    itinerary_id = request.POST.get('itinerary_id')
    itinerary = get_object_or_404(Itinerary, pk=itinerary_id, user=request.user)

    try:
        day_number = int(request.POST.get('day_number', 1))
    except (TypeError, ValueError):
        day_number = 1
    day_number = max(1, min(day_number, itinerary.total_days))

    booking_id = request.POST.get('booking_id')
    flight_id = request.POST.get('flight_id')
    hotel_id = request.POST.get('hotel_id')
    package_id = request.POST.get('package_id')

    if booking_id:
        booking = get_object_or_404(Booking, pk=booking_id, user=request.user)
        location = ''
        if booking.flight:
            location = f'{booking.flight.origin} → {booking.flight.destination}'
        elif booking.hotel:
            location = booking.hotel.address
        elif booking.package:
            location = booking.package.destination
        ItineraryItem.objects.create(
            itinerary=itinerary,
            day_number=day_number,
            item_type=booking.booking_type,
            title=booking.item_title,
            location=location,
            notes=f'Booking Ref: {booking.reference_code} ({booking.get_status_display()})',
            booking=booking,
            flight=booking.flight,
            hotel=booking.hotel,
            package=booking.package,
        )
        messages.success(request, f'Added booking {booking.reference_code} to "{itinerary.title}" (Day {day_number}).')
    elif flight_id:
        flight = get_object_or_404(Flight, pk=flight_id, is_active=True)
        ItineraryItem.objects.create(
            itinerary=itinerary,
            day_number=day_number,
            item_type=ItineraryItem.ItemType.FLIGHT,
            title=f'Flight {flight.flight_number}: {flight.origin} → {flight.destination}',
            location=f'{flight.origin_code or flight.origin} → {flight.destination_code or flight.destination}',
            start_time=flight.departure_time.time(),
            notes=f'Saved option • ₹{flight.price:,.0f}',
            flight=flight,
        )
        messages.success(request, f'Saved Flight {flight.flight_number} to "{itinerary.title}".')
    elif hotel_id:
        hotel = get_object_or_404(Hotel, pk=hotel_id, is_active=True)
        ItineraryItem.objects.create(
            itinerary=itinerary,
            day_number=day_number,
            item_type=ItineraryItem.ItemType.HOTEL,
            title=f'Stay: {hotel.name}',
            location=hotel.address,
            notes=f'Saved option • ₹{hotel.price_per_night:,.0f}/night',
            hotel=hotel,
        )
        messages.success(request, f'Saved {hotel.name} to "{itinerary.title}".')
    elif package_id:
        package = get_object_or_404(TravelPackage, pk=package_id, is_active=True)
        ItineraryItem.objects.create(
            itinerary=itinerary,
            day_number=day_number,
            item_type=ItineraryItem.ItemType.PACKAGE,
            title=package.title,
            location=package.destination,
            notes=f'{package.duration_label} • ₹{package.price_per_person:,.0f}/person',
            package=package,
        )
        messages.success(request, f'Saved package "{package.title}" to "{itinerary.title}".')
    else:
        messages.error(request, 'No travel item selected.')

    return redirect('bookings:itinerary_detail', pk=itinerary.pk)
