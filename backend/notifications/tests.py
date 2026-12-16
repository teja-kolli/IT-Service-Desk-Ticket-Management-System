from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import CustomUser
from notifications.models import Notification
from tickets.models import Ticket


class NotificationTests(APITestCase):
    def setUp(self):
        self.employee = CustomUser.objects.create_user(
            email="notify.employee@example.com", full_name="Notify Employee",
            password="StrongPass123!", role="employee",
        )
        self.other = CustomUser.objects.create_user(
            email="notify.other@example.com", full_name="Other Employee",
            password="StrongPass123!", role="employee",
        )
        self.ticket = Ticket.objects.create(
            title="Printer issue", description="Printer is offline", category="hardware",
            created_by=self.employee,
        )
        self.notification = Notification.objects.create(
            recipient=self.employee, ticket=self.ticket, type="status_changed",
            title="Ticket updated", message="Your ticket was updated.",
        )

    def test_user_only_sees_own_notifications(self):
        self.client.force_authenticate(self.other)
        response = self.client.get(reverse("notifications"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["unread_count"], 0)

        self.client.force_authenticate(self.employee)
        response = self.client.get(reverse("notifications"))
        self.assertEqual(response.data["unread_count"], 1)

    def test_mark_single_notification_read(self):
        self.client.force_authenticate(self.employee)
        response = self.client.patch(reverse("notification-read", args=[self.notification.id]))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.notification.refresh_from_db()
        self.assertTrue(self.notification.is_read)

    def test_user_cannot_read_someone_elses_notification(self):
        self.client.force_authenticate(self.other)
        response = self.client.patch(reverse("notification-read", args=[self.notification.id]))
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_mark_all_read(self):
        self.client.force_authenticate(self.employee)
        response = self.client.post(reverse("notifications-read-all"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(Notification.objects.filter(recipient=self.employee, is_read=False).count(), 0)
