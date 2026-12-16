from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import CustomUser
from tickets.models import Ticket


class DashboardPermissionTests(APITestCase):
    def setUp(self):
        self.employee = CustomUser.objects.create_user(
            email="dash.employee@example.com", full_name="Dash Employee",
            password="StrongPass123!", role="employee",
        )
        self.agent = CustomUser.objects.create_user(
            email="dash.agent@example.com", full_name="Dash Agent",
            password="StrongPass123!", role="agent",
        )
        self.admin = CustomUser.objects.create_user(
            email="dash.admin@example.com", full_name="Dash Admin",
            password="StrongPass123!", role="admin",
        )
        self.ticket = Ticket.objects.create(
            title="VPN access", description="VPN is failing", category="network",
            priority="high", created_by=self.employee, assigned_to=self.agent,
        )

    def test_employee_dashboard_only_counts_own_tickets(self):
        self.client.force_authenticate(self.employee)
        response = self.client.get(reverse("dashboard-employee"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["stats"]["total"], 1)
        self.assertIn("charts", response.data)

    def test_employee_cannot_access_agent_dashboard(self):
        self.client.force_authenticate(self.employee)
        response = self.client.get(reverse("dashboard-agent"))
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_agent_dashboard(self):
        self.client.force_authenticate(self.agent)
        response = self.client.get(reverse("dashboard-agent"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["stats"]["total"], 1)

    def test_admin_dashboard_and_analytics_include_workload(self):
        self.client.force_authenticate(self.admin)
        response = self.client.get(reverse("dashboard-admin"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("workload", response.data)
        self.assertIn("users", response.data)
        self.assertEqual(response.data["recent_tickets"][0]["ticket_id"], self.ticket.ticket_id)

        analytics = self.client.get(reverse("admin-analytics"))
        self.assertEqual(analytics.status_code, status.HTTP_200_OK)
        self.assertIn("charts", analytics.data)

    def test_employee_cannot_access_admin_analytics(self):
        self.client.force_authenticate(self.employee)
        response = self.client.get(reverse("admin-analytics"))
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_can_toggle_user_deactivation(self):
        self.client.force_authenticate(self.admin)
        response = self.client.patch(
            reverse("admin-user-detail", args=[self.employee.id]),
            {"is_deactivated": True},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.employee.refresh_from_db()
        self.assertFalse(self.employee.is_active)
        self.assertTrue(self.employee.is_deactivated)
