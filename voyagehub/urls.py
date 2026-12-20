"""Root URL configuration for MY TRIP."""
from django.contrib import admin
from django.urls import include, path

admin.site.site_header = 'MY TRIP Administration'
admin.site.site_title = 'MY TRIP Admin'
admin.site.index_title = 'Travel & Tourism Data Management'

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('core.urls')),
    path('accounts/', include('accounts.urls')),
    path('bookings/', include('bookings.urls')),
    path('chatbot/', include('chatbot.urls')),
]
