from django.urls import path

from . import views

app_name = 'accounts'

urlpatterns = [
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('profile/', views.profile_view, name='profile'),
    path('dashboard/', views.user_dashboard, name='dashboard'),

    # Custom Admin Dashboard & CRUD
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('admin-dashboard/users/', views.admin_users, name='admin_users'),
    path('admin-dashboard/bookings/', views.admin_bookings, name='admin_bookings'),
    path('admin-dashboard/bookings/<int:pk>/<str:action>/', views.admin_booking_status, name='admin_booking_status'),

    path('admin-dashboard/flights/', views.admin_flights, name='admin_flights'),
    path('admin-dashboard/flights/new/', views.admin_flight_form, name='admin_flight_create'),
    path('admin-dashboard/flights/<int:pk>/edit/', views.admin_flight_form, name='admin_flight_edit'),
    path('admin-dashboard/flights/<int:pk>/delete/', views.admin_flight_delete, name='admin_flight_delete'),

    path('admin-dashboard/hotels/', views.admin_hotels, name='admin_hotels'),
    path('admin-dashboard/hotels/new/', views.admin_hotel_form, name='admin_hotel_create'),
    path('admin-dashboard/hotels/<int:pk>/edit/', views.admin_hotel_form, name='admin_hotel_edit'),
    path('admin-dashboard/hotels/<int:pk>/delete/', views.admin_hotel_delete, name='admin_hotel_delete'),

    path('admin-dashboard/packages/', views.admin_packages, name='admin_packages'),
    path('admin-dashboard/packages/new/', views.admin_package_form, name='admin_package_create'),
    path('admin-dashboard/packages/<int:pk>/edit/', views.admin_package_form, name='admin_package_edit'),
    path('admin-dashboard/packages/<int:pk>/delete/', views.admin_package_delete, name='admin_package_delete'),
]
