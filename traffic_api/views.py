from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.contrib.auth import authenticate
from rest_framework.authtoken.models import Token

# In-memory storage for live dashboard
latest_traffic_state = {
    "lanes": [
        {"id": 1, "density": 0, "emergency": False, "status": "RED", "timer": 0},
        {"id": 2, "density": 0, "emergency": False, "status": "RED", "timer": 0},
        {"id": 3, "density": 0, "emergency": False, "status": "RED", "timer": 0},
        {"id": 4, "density": 0, "emergency": False, "status": "RED", "timer": 0}
    ]
}

class TrafficLogListCreate(APIView):
    def get_permissions(self):
        """
        Custom Logic:
        - GET requests (React Dashboard) -> Require Login
        - POST requests (Python AI Script) -> Allow Everyone
        """
        if self.request.method == 'POST':
            return [AllowAny()]
        return [IsAuthenticated()]

    def get(self, request):
        return Response(latest_traffic_state)

    def post(self, request):
        global latest_traffic_state
        latest_traffic_state = request.data
        return Response({"status": "success"}, status=201)

class LoginView(APIView):
    permission_classes = [AllowAny] # Everyone can access login page

    def post(self, request):
        username = request.data.get("username")
        password = request.data.get("password")
        user = authenticate(username=username, password=password)

        if user:
            token, _ = Token.objects.get_or_create(user=user)
            return Response({"token": token.key, "username": user.username})
        else:
            return Response({"error": "Invalid Credentials"}, status=400)
        

class UserProfileView(APIView):
    permission_classes = [IsAuthenticated] # Only logged-in users

    def get(self, request):
        user = request.user
        return Response({
            "username": user.username,
            "email": user.email,
            "is_superuser": user.is_superuser,
            "date_joined": user.date_joined
        })