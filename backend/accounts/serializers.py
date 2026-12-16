from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from rest_framework_simplejwt.exceptions import AuthenticationFailed, InvalidToken, TokenError
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer, TokenRefreshSerializer
from rest_framework_simplejwt.settings import api_settings
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.utils import get_md5_hash_password

from .models import CustomUser


class UserSerializer(serializers.ModelSerializer):
    role_display = serializers.CharField(source="get_role_display", read_only=True)

    class Meta:
        model = CustomUser
        fields = [
            "id", "email", "full_name", "phone", "department", "role", "role_display",
            "is_active", "is_deactivated", "date_joined", "last_login",
        ]
        read_only_fields = ["id", "date_joined", "last_login", "is_deactivated"]


class UserSummarySerializer(serializers.ModelSerializer):
    """Minimal, non-sensitive identity used when embedding users in other payloads."""

    role_display = serializers.CharField(source="get_role_display", read_only=True)

    class Meta:
        model = CustomUser
        fields = ["id", "email", "full_name", "role", "role_display"]
        read_only_fields = fields


class ProfileSerializer(serializers.ModelSerializer):
    """Serializer for a user's own profile. Role and account-state fields are immutable."""

    role_display = serializers.CharField(source="get_role_display", read_only=True)

    class Meta:
        model = CustomUser
        fields = [
            "id", "email", "full_name", "phone", "department", "role", "role_display",
            "is_active", "is_deactivated", "date_joined", "last_login",
        ]
        read_only_fields = [
            "id", "email", "role", "role_display", "is_active", "is_deactivated",
            "date_joined", "last_login",
        ]


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, validators=[validate_password])
    password_confirm = serializers.CharField(write_only=True)

    class Meta:
        model = CustomUser
        fields = ["id", "email", "full_name", "password", "password_confirm", "phone", "department"]

    def validate_email(self, value):
        email = value.strip().lower()
        if CustomUser.objects.filter(email__iexact=email).exists():
            raise serializers.ValidationError("A user with this email already exists.")
        return email

    def validate(self, attrs):
        if attrs.get("password") != attrs.get("password_confirm"):
            raise serializers.ValidationError({"password_confirm": "Passwords do not match."})
        return attrs

    def create(self, validated_data):
        validated_data.pop("password_confirm")
        password = validated_data.pop("password")
        return CustomUser.objects.create_user(password=password, role=CustomUser.Role.EMPLOYEE, **validated_data)


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        email = attrs["email"].strip().lower()
        user = authenticate(email=email, password=attrs["password"])
        if not user:
            raise serializers.ValidationError("Invalid email or password.")
        if not user.is_active or user.is_deactivated:
            raise serializers.ValidationError("This account has been deactivated.")
        attrs["user"] = user
        return attrs


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token["email"] = user.email
        token["role"] = user.role
        token["full_name"] = user.full_name
        return token

    def validate(self, attrs):
        if attrs.get(self.username_field):
            attrs[self.username_field] = attrs[self.username_field].strip().lower()
        data = super().validate(attrs)
        if self.user.is_deactivated:
            raise serializers.ValidationError("This account has been deactivated.")
        data["user"] = UserSerializer(self.user).data
        return data


class RevokingTokenRefreshSerializer(TokenRefreshSerializer):
    """Reject refresh tokens issued before the user's password changed."""

    def validate(self, attrs):
        try:
            refresh = RefreshToken(attrs["refresh"])
        except TokenError as exc:
            raise InvalidToken({"detail": str(exc)}) from exc

        user_id = refresh.payload.get(api_settings.USER_ID_CLAIM)
        if not user_id:
            raise AuthenticationFailed(
                self.error_messages["no_active_account"], "no_active_account"
            )
        try:
            user = get_user_model().objects.get(
                **{api_settings.USER_ID_FIELD: user_id}
            )
        except get_user_model().DoesNotExist as exc:
            raise AuthenticationFailed(
                self.error_messages["no_active_account"], "no_active_account"
            ) from exc

        if not api_settings.USER_AUTHENTICATION_RULE(user):
            raise AuthenticationFailed(
                self.error_messages["no_active_account"], "no_active_account"
            )
        if api_settings.CHECK_REVOKE_TOKEN:
            token_hash = refresh.get(api_settings.REVOKE_TOKEN_CLAIM)
            if not token_hash or token_hash != get_md5_hash_password(user.password):
                raise AuthenticationFailed(
                    "The user's password has been changed.", code="password_changed"
                )

        return super().validate(attrs)


class LogoutSerializer(serializers.Serializer):
    refresh = serializers.CharField()


class AdminUserCreateSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=False, validators=[validate_password])

    class Meta:
        model = CustomUser
        fields = [
            "id", "email", "full_name", "password", "phone", "department",
            "role", "is_active", "is_deactivated",
        ]

    def validate_email(self, value):
        email = value.strip().lower()
        queryset = CustomUser.objects.filter(email__iexact=email)
        if self.instance:
            queryset = queryset.exclude(pk=self.instance.pk)
        if queryset.exists():
            raise serializers.ValidationError("A user with this email already exists.")
        return email

    def validate(self, attrs):
        if not self.instance and not attrs.get("password"):
            raise serializers.ValidationError({"password": "A password is required for new accounts."})
        return attrs

    def create(self, validated_data):
        password = validated_data.pop("password")
        role = validated_data.pop("role", CustomUser.Role.EMPLOYEE)
        if validated_data.get("is_deactivated"):
            validated_data["is_active"] = False
        elif validated_data.get("is_active") is False:
            validated_data["is_deactivated"] = True
        return CustomUser.objects.create_user(password=password, role=role, **validated_data)

    def update(self, instance, validated_data):
        password = validated_data.pop("password", None)
        if "is_deactivated" in validated_data:
            validated_data["is_active"] = not validated_data["is_deactivated"]
        elif "is_active" in validated_data:
            validated_data["is_deactivated"] = not validated_data["is_active"]
        instance = super().update(instance, validated_data)
        if password:
            instance.set_password(password)
            instance.save(update_fields=["password"])
        return instance
