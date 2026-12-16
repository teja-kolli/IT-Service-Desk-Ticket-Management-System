from drf_spectacular.contrib.rest_framework_simplejwt import SimpleJWTScheme
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import AuthenticationFailed


def user_authentication_rule(user):
    """Reject JWTs for users who are inactive or explicitly deactivated."""
    return bool(
        user
        and user.is_active
        and not getattr(user, "is_deactivated", False)
    )


class DeactivatedAwareJWTAuthentication(JWTAuthentication):
    """JWT authentication that also honours the application deactivation flag."""

    def get_user(self, validated_token):
        user = super().get_user(validated_token)
        if getattr(user, "is_deactivated", False):
            raise AuthenticationFailed("User is deactivated", code="user_deactivated")
        return user


class DeactivatedAwareJWTScheme(SimpleJWTScheme):
    """Describe the custom authenticator as the standard ``jwtAuth`` scheme."""

    target_class = "accounts.authentication.DeactivatedAwareJWTAuthentication"
