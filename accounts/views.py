from django.contrib import messages
from django.contrib.auth import get_user_model, login, logout
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db.models import Count, Q, Sum
from django.db.models.deletion import ProtectedError
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from bookings.models import Booking, Itinerary
from bookings.services import cancel_booking, confirm_booking
from core.models import Flight, Hotel, TravelPackage
from .decorators import staff_required
from .forms import (
    FlightAdminForm,
    HotelAdminForm,
    LoginForm,
    PackageDayFormSet,
    ProfileUpdateForm,
    RegisterForm,
    TravelPackageAdminForm,
    UserUpdateForm,
)
from .models import UserProfile

User = get_user_model()


def register_view(request):
    if request.user.is_authenticated:
        return redirect('accounts:dashboard')

    form = RegisterForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, f'Welcome to MY TRIP, {user.first_name or user.username}! Your account is ready.')
        return redirect('accounts:dashboard')

    return render(request, 'accounts/register.html', {'form': form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('accounts:admin_dashboard' if request.user.is_staff else 'accounts:dashboard')

    form = LoginForm(request, data=request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.get_user()
        login(request, user)
        messages.success(request, f'Welcome back, {user.first_name or user.username}!')
        next_url = request.POST.get('next') or request.GET.get('next')
        if next_url and next_url.startswith('/'):
            return redirect(next_url)
        return redirect('accounts:admin_dashboard' if user.is_staff else 'accounts:dashboard')

    return render(request, 'accounts/login.html', {'form': form, 'next': request.GET.get('next', '')})


@require_POST
def logout_view(request):
    logout(request)
    messages.info(request, 'You have been signed out safely.')
    return redirect('core:home')


@login_required
def profile_view(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    if request.method == 'POST':
        user_form = UserUpdateForm(request.POST, instance=request.user)
        profile_form = ProfileUpdateForm(request.POST, instance=profile)
        if user_form.is_valid() and profile_form.is_valid():
            user_form.save()
            profile_form.save()
            messages.success(request, 'Your profile has been updated.')
            return redirect('accounts:profile')
    else:
        user_form = UserUpdateForm(instance=request.user)
        profile_form = ProfileUpdateForm(instance=profile)

    return render(request, 'accounts/profile.html', {
        'user_form': user_form,
        'profile_form': profile_form,
    })


@login_required
def user_dashboard(request):
    bookings_qs = Booking.objects.filter(user=request.user).select_related('flight', 'hotel', 'package')
    recent_bookings = bookings_qs[:6]
    itineraries = Itinerary.objects.filter(user=request.user).prefetch_related('items')[:4]

    summary = {
        'total_bookings': bookings_qs.count(),
        'confirmed_count': bookings_qs.filter(status=Booking.Status.CONFIRMED).count(),
        'pending_count': bookings_qs.filter(status=Booking.Status.PENDING).count(),
        'cancelled_count': bookings_qs.filter(status=Booking.Status.CANCELLED).count(),
        'itinerary_count': Itinerary.objects.filter(user=request.user).count(),
        'total_spent': bookings_qs.filter(status=Booking.Status.CONFIRMED).aggregate(s=Sum('total_price'))['s'] or 0,
    }
    return render(request, 'accounts/user_dashboard.html', {
        'summary': summary,
        'recent_bookings': recent_bookings,
        'itineraries': itineraries,
    })


# ---------------- Custom Admin Dashboard ---------------- #

@staff_required
def admin_dashboard(request):
    bookings_qs = Booking.objects.select_related('user', 'flight', 'hotel', 'package')
    metrics = {
        'total_users': User.objects.count(),
        'total_bookings': bookings_qs.count(),
        'pending_bookings': bookings_qs.filter(status=Booking.Status.PENDING).count(),
        'confirmed_bookings': bookings_qs.filter(status=Booking.Status.CONFIRMED).count(),
        'cancelled_bookings': bookings_qs.filter(status=Booking.Status.CANCELLED).count(),
        'confirmed_revenue': bookings_qs.filter(status=Booking.Status.CONFIRMED).aggregate(s=Sum('total_price'))['s'] or 0,
        'active_flights': Flight.objects.filter(is_active=True).count(),
        'active_hotels': Hotel.objects.filter(is_active=True).count(),
        'active_packages': TravelPackage.objects.filter(is_active=True).count(),
    }
    recent_bookings = bookings_qs[:10]
    recent_users = User.objects.order_by('-date_joined')[:6]

    return render(request, 'accounts/admin_dashboard.html', {
        'metrics': metrics,
        'recent_bookings': recent_bookings,
        'recent_users': recent_users,
        'admin_tab': 'overview',
    })


@staff_required
def admin_users(request):
    q = request.GET.get('q', '').strip()
    users = User.objects.select_related('profile').annotate(
        booking_count=Count('bookings'),
    ).order_by('-date_joined')
    if q:
        users = users.filter(Q(username__icontains=q) | Q(email__icontains=q) | Q(first_name__icontains=q) | Q(last_name__icontains=q))
    return render(request, 'accounts/admin_users.html', {
        'users': users,
        'q': q,
        'admin_tab': 'users',
    })


@staff_required
def admin_bookings(request):
    status_filter = request.GET.get('status', '').strip()
    type_filter = request.GET.get('type', '').strip()
    q = request.GET.get('q', '').strip()

    bookings_qs = Booking.objects.select_related('user', 'flight', 'hotel', 'package')
    if status_filter in Booking.Status.values:
        bookings_qs = bookings_qs.filter(status=status_filter)
    if type_filter in Booking.BookingType.values:
        bookings_qs = bookings_qs.filter(booking_type=type_filter)
    if q:
        bookings_qs = bookings_qs.filter(
            Q(reference_code__icontains=q)
            | Q(user__username__icontains=q)
            | Q(user__email__icontains=q)
        )

    return render(request, 'accounts/admin_bookings.html', {
        'bookings': bookings_qs,
        'status_filter': status_filter,
        'type_filter': type_filter,
        'q': q,
        'status_choices': Booking.Status.choices,
        'type_choices': Booking.BookingType.choices,
        'admin_tab': 'bookings',
    })


@staff_required
@require_POST
def admin_booking_status(request, pk, action):
    booking = get_object_or_404(Booking, pk=pk)
    try:
        if action == 'confirm':
            confirm_booking(booking)
            messages.success(request, f'Booking {booking.reference_code} confirmed.')
        elif action == 'cancel':
            cancel_booking(booking)
            messages.warning(request, f'Booking {booking.reference_code} cancelled and inventory restored.')
        else:
            messages.error(request, 'Invalid booking action.')
    except ValidationError as exc:
        messages.error(request, exc.messages[0] if hasattr(exc, 'messages') else str(exc))

    next_url = request.POST.get('next')
    if next_url and next_url.startswith('/'):
        return redirect(next_url)
    return redirect('accounts:admin_bookings')


# Flights CRUD
@staff_required
def admin_flights(request):
    flights = Flight.objects.select_related('airline').order_by('departure_time')
    return render(request, 'accounts/admin_flights.html', {
        'flights': flights,
        'admin_tab': 'flights',
    })


@staff_required
def admin_flight_form(request, pk=None):
    instance = get_object_or_404(Flight, pk=pk) if pk else None
    form = FlightAdminForm(request.POST or None, instance=instance)
    if request.method == 'POST' and form.is_valid():
        flight = form.save()
        messages.success(request, f'Flight {flight.flight_number} saved successfully.')
        return redirect('accounts:admin_flights')
    return render(request, 'accounts/admin_entity_form.html', {
        'form': form,
        'title': f'Edit Flight {instance.flight_number}' if instance else 'Add New Flight',
        'back_url': 'accounts:admin_flights',
        'admin_tab': 'flights',
    })


@staff_required
@require_POST
def admin_flight_delete(request, pk):
    flight = get_object_or_404(Flight, pk=pk)
    try:
        num = flight.flight_number
        flight.delete()
        messages.success(request, f'Flight {num} deleted.')
    except ProtectedError:
        flight.is_active = False
        flight.save(update_fields=['is_active'])
        messages.warning(request, f'Flight {flight.flight_number} has existing bookings so it was deactivated instead.')
    return redirect('accounts:admin_flights')


# Hotels CRUD
@staff_required
def admin_hotels(request):
    hotels = Hotel.objects.all().order_by('city', 'name')
    return render(request, 'accounts/admin_hotels.html', {
        'hotels': hotels,
        'admin_tab': 'hotels',
    })


@staff_required
def admin_hotel_form(request, pk=None):
    instance = get_object_or_404(Hotel, pk=pk) if pk else None
    form = HotelAdminForm(request.POST or None, instance=instance)
    if request.method == 'POST' and form.is_valid():
        hotel = form.save()
        messages.success(request, f'Hotel "{hotel.name}" saved successfully.')
        return redirect('accounts:admin_hotels')
    return render(request, 'accounts/admin_entity_form.html', {
        'form': form,
        'title': f'Edit Hotel: {instance.name}' if instance else 'Add New Hotel',
        'back_url': 'accounts:admin_hotels',
        'admin_tab': 'hotels',
    })


@staff_required
@require_POST
def admin_hotel_delete(request, pk):
    hotel = get_object_or_404(Hotel, pk=pk)
    try:
        name = hotel.name
        hotel.delete()
        messages.success(request, f'Hotel "{name}" deleted.')
    except ProtectedError:
        hotel.is_active = False
        hotel.save(update_fields=['is_active'])
        messages.warning(request, f'Hotel "{hotel.name}" has existing bookings so it was deactivated instead.')
    return redirect('accounts:admin_hotels')


# Packages CRUD (with PackageDay inline formset)
@staff_required
def admin_packages(request):
    packages = TravelPackage.objects.prefetch_related('days').order_by('-is_featured', 'title')
    return render(request, 'accounts/admin_packages.html', {
        'packages': packages,
        'admin_tab': 'packages',
    })


@staff_required
def admin_package_form(request, pk=None):
    instance = get_object_or_404(TravelPackage, pk=pk) if pk else None
    form = TravelPackageAdminForm(request.POST or None, instance=instance)
    formset = PackageDayFormSet(request.POST or None, instance=instance)
    if request.method == 'POST' and form.is_valid() and formset.is_valid():
        package = form.save()
        formset.instance = package
        formset.save()
        messages.success(request, f'Package "{package.title}" saved successfully.')
        return redirect('accounts:admin_packages')
    return render(request, 'accounts/admin_package_form.html', {
        'form': form,
        'formset': formset,
        'title': f'Edit Package: {instance.title}' if instance else 'Add New Travel Package',
        'admin_tab': 'packages',
    })


@staff_required
@require_POST
def admin_package_delete(request, pk):
    package = get_object_or_404(TravelPackage, pk=pk)
    try:
        title = package.title
        package.delete()
        messages.success(request, f'Package "{title}" deleted.')
    except ProtectedError:
        package.is_active = False
        package.save(update_fields=['is_active'])
        messages.warning(request, f'Package "{package.title}" has existing bookings so it was deactivated instead.')
    return redirect('accounts:admin_packages')
