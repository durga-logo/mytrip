from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from core.models import Flight, Hotel, TravelPackage
from .models import Booking


@transaction.atomic
def create_flight_booking(*, user, flight_id: int, passengers: int, special_requests: str = '') -> Booking:
    flight = Flight.objects.select_for_update().get(pk=flight_id, is_active=True)
    if flight.departure_time.date() < timezone.localdate():
        raise ValidationError('This flight has already departed.')
    if passengers < 1:
        raise ValidationError('At least 1 passenger is required.')
    if flight.available_seats < passengers:
        raise ValidationError(f'Only {flight.available_seats} seat(s) remain on this flight.')

    flight.available_seats -= passengers
    flight.save(update_fields=['available_seats'])

    unit_price = flight.price
    total_price = (unit_price * Decimal(passengers)).quantize(Decimal('0.01'))
    return Booking.objects.create(
        user=user,
        booking_type=Booking.BookingType.FLIGHT,
        flight=flight,
        travel_date=flight.departure_time.date(),
        quantity=passengers,
        unit_price=unit_price,
        total_price=total_price,
        status=Booking.Status.PENDING,
        special_requests=special_requests.strip(),
    )


@transaction.atomic
def create_hotel_booking(
    *,
    user,
    hotel_id: int,
    check_in_date,
    check_out_date,
    rooms: int,
    special_requests: str = '',
) -> Booking:
    today = timezone.localdate()
    if check_in_date < today:
        raise ValidationError('Check-in date cannot be in the past.')
    if check_out_date <= check_in_date:
        raise ValidationError('Check-out date must be after check-in date.')
    if rooms < 1:
        raise ValidationError('At least 1 room is required.')

    hotel = Hotel.objects.select_for_update().get(pk=hotel_id, is_active=True)
    if hotel.available_rooms < rooms:
        raise ValidationError(f'Only {hotel.available_rooms} room(s) are currently available.')

    hotel.available_rooms -= rooms
    hotel.save(update_fields=['available_rooms'])

    nights = (check_out_date - check_in_date).days
    unit_price = hotel.price_per_night
    total_price = (unit_price * Decimal(rooms) * Decimal(nights)).quantize(Decimal('0.01'))
    return Booking.objects.create(
        user=user,
        booking_type=Booking.BookingType.HOTEL,
        hotel=hotel,
        check_in_date=check_in_date,
        check_out_date=check_out_date,
        travel_date=check_in_date,
        quantity=rooms,
        unit_price=unit_price,
        total_price=total_price,
        status=Booking.Status.PENDING,
        special_requests=special_requests.strip(),
    )


@transaction.atomic
def create_package_booking(
    *,
    user,
    package_id: int,
    travel_date,
    travelers: int,
    special_requests: str = '',
) -> Booking:
    if travel_date < timezone.localdate():
        raise ValidationError('Travel date cannot be in the past.')
    if travelers < 1:
        raise ValidationError('At least 1 traveler is required.')

    package = TravelPackage.objects.select_for_update().get(pk=package_id, is_active=True)
    if package.available_slots < travelers:
        raise ValidationError(f'Only {package.available_slots} slot(s) remain for this package.')

    package.available_slots -= travelers
    package.save(update_fields=['available_slots'])

    unit_price = package.price_per_person
    total_price = (unit_price * Decimal(travelers)).quantize(Decimal('0.01'))
    return Booking.objects.create(
        user=user,
        booking_type=Booking.BookingType.PACKAGE,
        package=package,
        travel_date=travel_date,
        quantity=travelers,
        unit_price=unit_price,
        total_price=total_price,
        status=Booking.Status.PENDING,
        special_requests=special_requests.strip(),
    )


@transaction.atomic
def cancel_booking(booking: Booking) -> Booking:
    booking = Booking.objects.select_for_update().get(pk=booking.pk)
    if booking.status == Booking.Status.CANCELLED:
        return booking

    if booking.booking_type == Booking.BookingType.FLIGHT and booking.flight_id:
        flight = Flight.objects.select_for_update().get(pk=booking.flight_id)
        flight.available_seats = min(flight.total_seats, flight.available_seats + booking.quantity)
        flight.save(update_fields=['available_seats'])
    elif booking.booking_type == Booking.BookingType.HOTEL and booking.hotel_id:
        hotel = Hotel.objects.select_for_update().get(pk=booking.hotel_id)
        hotel.available_rooms = min(hotel.total_rooms, hotel.available_rooms + booking.quantity)
        hotel.save(update_fields=['available_rooms'])
    elif booking.booking_type == Booking.BookingType.PACKAGE and booking.package_id:
        package = TravelPackage.objects.select_for_update().get(pk=booking.package_id)
        package.available_slots = min(package.max_travelers, package.available_slots + booking.quantity)
        package.save(update_fields=['available_slots'])

    booking.status = Booking.Status.CANCELLED
    booking.save(update_fields=['status', 'updated_at'])
    return booking


@transaction.atomic
def confirm_booking(booking: Booking) -> Booking:
    booking = Booking.objects.select_for_update().get(pk=booking.pk)
    if booking.status == Booking.Status.CANCELLED:
        raise ValidationError('Cannot confirm a cancelled booking.')
    if booking.status == Booking.Status.CONFIRMED:
        return booking

    booking.status = Booking.Status.CONFIRMED
    booking.save(update_fields=['status', 'updated_at'])
    return booking
