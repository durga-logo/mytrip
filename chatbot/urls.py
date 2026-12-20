from django.urls import path

from . import views

app_name = 'chatbot'

urlpatterns = [
    path('api/message/', views.chat_message_api, name='message_api'),
]
