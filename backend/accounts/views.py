from django.db.models import Q
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from .models import CustomUser
from .permissions import IsAdmin
from .serializers import (
    AdminUserCreateSerializer,
    CustomTokenObtainPairSerializer,
    LoginSerializer,
    LogoutSerializer,
    ProfileSerializer,
    RegisterSerializer,
    RevokingTokenRefreshSerializer,
    UserSerializer,
)


class RegisterView(APIView):
    permission_classes = [AllowAny]
    serializer_class = RegisterSerializer
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "register"

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(
            {"success": True, "message": "Account created successfully.", "user": UserSerializer(user).data},
            status=status.HTTP_201_CREATED,
        )


class LoginView(APIView):
    """Compatibility endpoint returning JWT pair plus user profile."""

    permission_classes = [AllowAny]
    serializer_class = LoginSerializer
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"

    def post(self, request):
        from rest_framework_simplejwt.tokens import RefreshToken

        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data["user"]
        refresh = RefreshToken.for_user(user)
        return Response(
            {
                "success": True,
                "access": str(refresh.access_token),
                "refresh": str(refresh),
                "user": UserSerializer(user).data,
            }
        )


class TokenView(TokenObtainPairView):
    serializer_class = CustomTokenObtainPairSerializer
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "token"


class RefreshView(TokenRefreshView):
    serializer_class = RevokingTokenRefreshSerializer
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "refresh"


class LogoutView(APIView):
    """Blacklist a refresh token so it cannot be rotated or reused."""

    permission_classes = [AllowAny]
    serializer_class = LogoutSerializer
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "logout"

    def post(self, request):
        serializer = LogoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            RefreshToken(serializer.validated_data["refresh"]).blacklist()
        except TokenError:
            return Response(
                {"success": False, "message": "Invalid or expired refresh token."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response({"success": True, "message": "Logged out."})


class MeView(APIView):
    permission_classes = [IsAuthenticated]
    serializer_class = ProfileSerializer

    def get(self, request):
        return Response(ProfileSerializer(request.user).data)

    def patch(self, request):
        serializer = ProfileSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class AdminUserListCreateView(APIView):
    permission_classes = [IsAuthenticated, IsAdmin]
    serializer_class = UserSerializer

    @extend_schema(operation_id="admin_users_list", responses=UserSerializer(many=True))
    def get(self, request):
        queryset = CustomUser.objects.all()
        role = request.query_params.get("role")
        search = request.query_params.get("search")
        if role:
            queryset = queryset.filter(role=role)
        if search:
            queryset = queryset.filter(
                Q(full_name__icontains=search) | Q(email__icontains=search)
            )
        from config.pagination import StandardResultsSetPagination

        page = StandardResultsSetPagination().paginate_queryset(queryset, request, self)
        results = queryset if page is None else page
        return Response(
            {"count": queryset.count(), "results": UserSerializer(results, many=True).data}
        )

    def post(self, request):
        serializer = AdminUserCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)


class AdminUserDetailView(APIView):
    permission_classes = [IsAuthenticated, IsAdmin]
    serializer_class = AdminUserCreateSerializer

    def get_object(self, pk):
        from django.shortcuts import get_object_or_404

        return get_object_or_404(CustomUser, pk=pk)

    @extend_schema(operation_id="admin_users_retrieve", responses=UserSerializer)
    def get(self, request, pk=None):
        return Response(UserSerializer(self.get_object(pk)).data)

    def patch(self, request, pk=None):
        return self.update_user(request, pk)

    def put(self, request, pk=None):
        return self.update_user(request, pk)

    def update_user(self, request, pk):
        user = self.get_object(pk)
        serializer = AdminUserCreateSerializer(user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        # Inspect the validated payload so form-encoded ``"true"``/``"false"``
        # values cannot bypass the self-deactivation guard.
        deactivating_self = user == request.user and (
            serializer.validated_data.get("is_deactivated") is True
            or serializer.validated_data.get("is_active") is False
        )
        if deactivating_self:
            return Response(
                {"success": False, "message": "You cannot deactivate your own account."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        serializer.save()
        user.refresh_from_db()
        return Response(UserSerializer(user).data)


class AdminAgentListView(APIView):
    permission_classes = [IsAuthenticated, IsAdmin]
    serializer_class = UserSerializer

    def get(self, request):
        agents = CustomUser.objects.filter(role__in=["agent", "admin"])
        return Response(UserSerializer(agents, many=True).data)
