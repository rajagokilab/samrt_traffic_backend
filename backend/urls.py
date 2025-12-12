# backend/backend/urls.py

from django.contrib import admin
from django.urls import path, include  # 1. Make sure 'include' is imported here!

urlpatterns = [
    path('admin/', admin.site.urls),
    
    # 2. Add this line to connect your app's URLs
    path('api/', include('traffic_api.urls')), 
]