from django.contrib import admin

from .models import UserProfile


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'phone', 'preferred_city', 'updated_at')
    search_fields = ('user__username', 'user__email', 'phone', 'preferred_city')
