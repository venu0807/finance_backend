from rest_framework import generics, status, permissions
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework_simplejwt.tokens import RefreshToken

from .models import User
from .serializers import (
    RegisterSerializer,
    UserSerializer,
    UserUpdateSerializer,
    ChangePasswordSerializer,
    CustomTokenObtainPairSerializer,
)
from .permissions import IsAdmin


# ─── Auth Views ───────────────────────────────────────────────────────────────

class RegisterView(generics.CreateAPIView):
    """
    POST /api/auth/register/
    Public — anyone can register (as viewer by default).
    Only admins can register other admins/analysts via the role field,
    enforced via validate() below.
    """
    queryset = User.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]

    def perform_create(self, serializer):
        # Non-admins cannot self-assign elevated roles
        role = serializer.validated_data.get("role", User.Role.VIEWER)
        requester = self.request.user
        if role != User.Role.VIEWER and (not requester.is_authenticated or not requester.is_admin):
            serializer.validated_data["role"] = User.Role.VIEWER
        serializer.save()

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        return Response(
            {"success": True, "message": "User registered successfully.", "data": serializer.data},
            status=status.HTTP_201_CREATED,
        )


class LoginView(TokenObtainPairView):
    """POST /api/auth/login/"""
    serializer_class = CustomTokenObtainPairSerializer


class LogoutView(APIView):
    """POST /api/auth/logout/ — blacklists the refresh token."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        try:
            refresh_token = request.data.get("refresh")
            if not refresh_token:
                return Response({"success": False, "errors": {"refresh": "Refresh token required."}}, status=400)
            token = RefreshToken(refresh_token)
            token.blacklist()
            return Response({"success": True, "message": "Logged out successfully."})
        except Exception:
            return Response({"success": False, "errors": {"detail": "Invalid or expired token."}}, status=400)


class MeView(generics.RetrieveUpdateAPIView):
    """GET/PATCH /api/auth/me/ — current user profile."""
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", True)
        instance = self.get_object()
        serializer = UserUpdateSerializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        # Prevent role changes on self unless admin
        if "role" in serializer.validated_data and not request.user.is_admin:
            serializer.validated_data.pop("role")
        if "is_active" in serializer.validated_data and not request.user.is_admin:
            serializer.validated_data.pop("is_active")
        serializer.save()
        return Response({"success": True, "data": UserSerializer(instance).data})


class ChangePasswordView(APIView):
    """POST /api/auth/change-password/"""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response({"success": True, "message": "Password changed successfully."})


# ─── User Management Views (Admin only) ──────────────────────────────────────

class UserListCreateView(generics.ListCreateAPIView):
    """
    GET  /api/users/   — list all users (admin only)
    POST /api/users/   — create user (admin only)
    """
    queryset = User.objects.all()
    permission_classes = [IsAdmin]

    def get_serializer_class(self):
        return RegisterSerializer if self.request.method == "POST" else UserSerializer

    def list(self, request, *args, **kwargs):
        qs = self.get_queryset()
        # Optional filter by role or status
        role = request.query_params.get("role")
        is_active = request.query_params.get("is_active")
        if role:
            qs = qs.filter(role=role)
        if is_active is not None:
            qs = qs.filter(is_active=is_active.lower() == "true")
        serializer = UserSerializer(qs, many=True)
        return Response({"success": True, "count": qs.count(), "data": serializer.data})

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response({"success": True, "message": "User created.", "data": serializer.data}, status=201)


class UserDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    GET    /api/users/<id>/  — retrieve user (admin only)
    PATCH  /api/users/<id>/  — update role/status (admin only)
    DELETE /api/users/<id>/  — deactivate user (admin only)
    """
    queryset = User.objects.all()
    permission_classes = [IsAdmin]
    serializer_class = UserUpdateSerializer

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        return Response({"success": True, "data": UserSerializer(instance).data})

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", True)
        instance = self.get_object()
        serializer = UserUpdateSerializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response({"success": True, "data": UserSerializer(instance).data})

    def destroy(self, request, *args, **kwargs):
        """Soft-deactivate instead of hard delete."""
        instance = self.get_object()
        if instance == request.user:
            return Response({"success": False, "errors": {"detail": "Cannot deactivate your own account."}}, status=400)
        instance.is_active = False
        instance.save()
        return Response({"success": True, "message": f"User '{instance.username}' has been deactivated."})
