from django.urls import path
from .views import TrafficLogListCreate, LoginView, UserProfileView

urlpatterns = [
    path('logs/', TrafficLogListCreate.as_view()),
    path('login/', LoginView.as_view()),
    path('profile/', UserProfileView.as_view()), # <--- Add this new path
]