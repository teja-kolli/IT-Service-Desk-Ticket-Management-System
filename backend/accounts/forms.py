from django.contrib.auth.forms import UserChangeForm, UserCreationForm

from .models import CustomUser


class CustomUserCreationForm(UserCreationForm):
    """Admin add form for the email-based custom user model."""

    class Meta(UserCreationForm.Meta):
        model = CustomUser
        fields = ("email", "full_name", "role", "phone", "department")


class CustomUserChangeForm(UserChangeForm):
    """Admin change form for the email-based custom user model."""

    class Meta(UserChangeForm.Meta):
        model = CustomUser
        fields = "__all__"
