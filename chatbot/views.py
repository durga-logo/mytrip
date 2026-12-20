import json

from django.http import JsonResponse
from django.views.decorators.http import require_POST

from .engine import process_message


@require_POST
def chat_message_api(request):
    try:
        payload = json.loads(request.body.decode('utf-8')) if request.body else {}
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({'error': 'Invalid JSON payload.'}, status=400)

    message = str(payload.get('message', '')).strip()
    if len(message) > 500:
        return JsonResponse({'error': 'Message is too long (max 500 characters).'}, status=400)

    response_data = process_message(message, user=request.user)
    return JsonResponse(response_data)
