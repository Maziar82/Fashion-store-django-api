from django.contrib.auth import get_user_model
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from .models import Address
from .permissions import IsOwner
from .serializers import (
    AddressSerializer,
    RegisterSerializer,
    UserSerializer,
)

User = get_user_model()


class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"
    # TODO Phase 15/16: trigger email verification via Celery task on create.


class LoginView(TokenObtainPairView):
    """Returns access/refresh JWT pair. See simplejwt config in settings."""

    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"  # Phase 19 — brute-force protection on login attempts


class RefreshView(TokenRefreshView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"


class MeView(generics.RetrieveUpdateAPIView):
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user


class AddressViewSetMixin:
    serializer_class = AddressSerializer
    permission_classes = [permissions.IsAuthenticated, IsOwner]

    def get_queryset(self):
        return Address.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class AddressListCreateView(AddressViewSetMixin, generics.ListCreateAPIView):
    pass


class AddressDetailView(AddressViewSetMixin, generics.RetrieveUpdateDestroyAPIView):
    pass


class PasswordResetRequestView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"

    def post(self, request):
        # TODO Phase 15/16: generate PasswordResetToken and send via Celery email task.
        return Response({"detail": "If the email exists, a reset link was sent."}, status=status.HTTP_200_OK)


class PasswordResetConfirmView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"

    def post(self, request):
        # TODO: validate token, set new password, mark token used.
        return Response({"detail": "Password has been reset."}, status=status.HTTP_200_OK)
