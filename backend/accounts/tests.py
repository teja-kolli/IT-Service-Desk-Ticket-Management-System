from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from accounts.models import CustomUser


class AuthenticationTests(APITestCase):
    def test_register_creates_employee(self):
        response = self.client.post(
            reverse("register"),
            {
                "email": "new.employee@example.com",
                "full_name": "New Employee",
                "password": "StrongPass123!",
                "password_confirm": "StrongPass123!",
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        user = CustomUser.objects.get(email="new.employee@example.com")
        self.assertEqual(user.role, CustomUser.Role.EMPLOYEE)
        self.assertTrue(user.check_password("StrongPass123!"))

    def test_register_rejects_case_insensitive_duplicate_email(self):
        CustomUser.objects.create_user(
            email="duplicate@example.com",
            full_name="Existing User",
            password="StrongPass123!",
        )
        response = self.client.post(
            reverse("register"),
            {
                "email": "DUPLICATE@example.com",
                "full_name": "Duplicate User",
                "password": "StrongPass123!",
                "password_confirm": "StrongPass123!",
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_login_returns_tokens(self):
        CustomUser.objects.create_user(
            email="login@example.com", full_name="Login User", password="StrongPass123!"
        )
        response = self.client.post(
            reverse("login"),
            {"email": "login@example.com", "password": "StrongPass123!"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)
        self.assertEqual(response.data["user"]["email"], "login@example.com")

    def test_token_obtain_pair_works(self):
        CustomUser.objects.create_user(
            email="token@example.com", full_name="Token User", password="StrongPass123!"
        )
        response = self.client.post(
            reverse("token"),
            {"email": "token@example.com", "password": "StrongPass123!"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)
        self.assertIn("user", response.data)

    def test_me_requires_authentication(self):
        response = self.client.get(reverse("me"))
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_me_returns_profile(self):
        user = CustomUser.objects.create_user(
            email="me@example.com", full_name="Me User", password="StrongPass123!"
        )
        self.client.force_authenticate(user)
        response = self.client.get(reverse("me"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["email"], "me@example.com")


class TokenSecurityTests(APITestCase):
    def test_deactivated_user_tokens_are_rejected_even_with_stale_active_flag(self):
        user = CustomUser.objects.create_user(
            email="token.deactivated@example.com",
            full_name="Deactivated User",
            password="StrongPass123!",
        )
        # Simulate an inconsistent record edited through the Django admin
        # where only ``is_deactivated`` was set.
        user.is_deactivated = True
        user.save(update_fields=["is_deactivated"])
        self.assertTrue(user.is_active)

        refresh = RefreshToken.for_user(user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {refresh.access_token}")
        access_response = self.client.get(reverse("me"))
        self.assertEqual(access_response.status_code, status.HTTP_401_UNAUTHORIZED)

        refresh_response = self.client.post(
            reverse("token-refresh"), {"refresh": str(refresh)}, format="json"
        )
        self.assertEqual(refresh_response.status_code, status.HTTP_401_UNAUTHORIZED)


class ProfileSecurityTests(APITestCase):
    def setUp(self):
        self.employee = CustomUser.objects.create_user(
            email="profile.employee@example.com",
            full_name="Profile Employee",
            password="StrongPass123!",
            role=CustomUser.Role.EMPLOYEE,
        )
        self.admin = CustomUser.objects.create_user(
            email="profile.admin@example.com",
            full_name="Profile Admin",
            password="StrongPass123!",
            role=CustomUser.Role.ADMIN,
            is_staff=True,
            is_superuser=True,
        )

    def test_profile_patch_cannot_escalate_role_or_account_state(self):
        self.client.force_authenticate(self.employee)
        response = self.client.patch(
            reverse("me"),
            {"role": "admin", "is_active": False, "is_deactivated": True},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.employee.refresh_from_db()
        self.assertEqual(self.employee.role, CustomUser.Role.EMPLOYEE)
        self.assertTrue(self.employee.is_active)
        self.assertFalse(self.employee.is_deactivated)

    def test_admin_cannot_deactivate_self_using_is_active(self):
        self.client.force_authenticate(self.admin)
        response = self.client.patch(
            reverse("admin-user-detail", args=[self.admin.id]),
            {"is_active": False},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.is_active)
        self.assertFalse(self.admin.is_deactivated)

    def test_admin_cannot_deactivate_self_with_form_encoded_boolean(self):
        self.client.force_authenticate(self.admin)
        response = self.client.patch(
            reverse("admin-user-detail", args=[self.admin.id]),
            {"is_deactivated": "true"},
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.is_active)
        self.assertFalse(self.admin.is_deactivated)

    def test_admin_can_retrieve_a_user_and_employee_cannot(self):
        self.client.force_authenticate(self.employee)
        denied = self.client.get(reverse("admin-user-detail", args=[self.admin.id]))
        self.assertEqual(denied.status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(self.admin)
        response = self.client.get(reverse("admin-user-detail", args=[self.employee.id]))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["email"], self.employee.email)

    def test_admin_can_open_custom_user_admin_pages(self):
        self.client.force_login(self.admin)
        add_response = self.client.get(reverse("admin:accounts_customuser_add"))
        change_response = self.client.get(
            reverse("admin:accounts_customuser_change", args=[self.employee.id])
        )
        self.assertEqual(add_response.status_code, status.HTTP_200_OK)
        self.assertEqual(change_response.status_code, status.HTTP_200_OK)

    def test_admin_can_create_custom_user_from_admin(self):
        self.client.force_login(self.admin)
        response = self.client.post(
            reverse("admin:accounts_customuser_add"),
            {
                "email": "admin.created@example.com",
                "full_name": "Admin Created",
                "role": CustomUser.Role.AGENT,
                "phone": "",
                "department": "",
                "password1": "StrongPass123!",
                "password2": "StrongPass123!",
            },
        )
        self.assertEqual(response.status_code, status.HTTP_302_FOUND)
        user = CustomUser.objects.get(email="admin.created@example.com")
        self.assertTrue(user.check_password("StrongPass123!"))

    def test_admin_create_user_keeps_deactivation_state_consistent(self):
        self.client.force_authenticate(self.admin)
        response = self.client.post(
            reverse("admin-users"),
            {
                "email": "inactive.agent@example.com",
                "full_name": "Inactive Agent",
                "password": "StrongPass123!",
                "role": "agent",
                "is_deactivated": True,
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        user = CustomUser.objects.get(email="inactive.agent@example.com")
        self.assertFalse(user.is_active)
        self.assertTrue(user.is_deactivated)
