from django.urls import path

from . import views

app_name = 'bookings'

urlpatterns = [
    path('', views.booking_history, name='booking_history'),
    path('<int:pk>/', views.booking_detail, name='booking_detail'),
    path('<int:pk>/cancel/', views.cancel_user_booking, name='cancel_booking'),

    path('flight/<int:flight_id>/book/', views.book_flight, name='book_flight'),
    path('hotel/<int:hotel_id>/book/', views.book_hotel, name='book_hotel'),
    path('package/<int:package_id>/book/', views.book_package, name='book_package'),

    # Itinerary Planner
    path('itineraries/', views.itinerary_list, name='itinerary_list'),
    path('itineraries/add-item/', views.add_to_itinerary, name='add_to_itinerary'),
    path('itineraries/<int:pk>/', views.itinerary_detail, name='itinerary_detail'),
    path('itineraries/<int:pk>/edit/', views.itinerary_edit, name='itinerary_edit'),
    path('itineraries/<int:pk>/delete/', views.itinerary_delete, name='itinerary_delete'),
    path('itineraries/<int:pk>/items/add/', views.itinerary_add_item, name='itinerary_add_item'),
    path('itineraries/<int:pk>/items/<int:item_id>/remove/', views.itinerary_remove_item, name='itinerary_remove_item'),
]
