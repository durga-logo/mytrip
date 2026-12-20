"""WSGI config for VoyageHub Travel and Tourism Management System."""
import os
from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'voyagehub.settings')
application = get_wsgi_application()
