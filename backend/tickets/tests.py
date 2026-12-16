from io import StringIO

from django.core.management import call_command
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import CustomUser
from tickets.models import Ticket


class TicketAPITests(APITestCase):
    def setUp(self):
        self.employee = CustomUser.objects.create_user(
            email="employee@example.com", full_name="Employee One",
            password="StrongPass123!", role=CustomUser.Role.EMPLOYEE,
        )
        self.other_employee = CustomUser.objects.create_user(
            email="other@example.com", full_name="Employee Two",
            password="StrongPass123!", role=CustomUser.Role.EMPLOYEE,
        )
        self.agent = CustomUser.objects.create_user(
            email="agent@example.com", full_name="Agent One",
            password="StrongPass123!", role=CustomUser.Role.AGENT,
        )
        self.other_agent = CustomUser.objects.create_user(
            email="agent2@example.com", full_name="Agent Two",
            password="StrongPass123!", role=CustomUser.Role.AGENT,
        )
        self.admin = CustomUser.objects.create_user(
            email="admin@example.com", full_name="Admin One",
            password="StrongPass123!", role=CustomUser.Role.ADMIN,
        )
        self.ticket = Ticket.objects.create(
            title="Laptop will not start", description="No power at all",
            category=Ticket.Category.HARDWARE, priority=Ticket.Priority.HIGH,
            created_by=self.employee,
        )

    def test_ticket_creation_assigns_unique_id_and_history(self):
        self.client.force_authenticate(self.employee)
        response = self.client.post(
            reverse("ticket-list"),
            {
                "title": "VPN not working",
                "description": "Cannot connect from home",
                "category": "network",
                "priority": "high",
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["ticket_id"], "TKT-1002")
        new_ticket = Ticket.objects.get(ticket_id=response.data["ticket_id"])
        self.assertTrue(new_ticket.history.filter(action="created").exists())

    def test_employee_sees_only_own_tickets(self):
        Ticket.objects.create(
            title="Other ticket", description="Private", category="software",
            created_by=self.other_employee,
        )
        self.client.force_authenticate(self.employee)
        response = self.client.get(reverse("ticket-list"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        ids = [item["ticket_id"] for item in response.data["results"]]
        self.assertEqual(ids, [self.ticket.ticket_id])

    def test_employee_cannot_view_other_ticket(self):
        other_ticket = Ticket.objects.create(
            title="Other ticket", description="Private", category="software",
            created_by=self.other_employee,
        )
        self.client.force_authenticate(self.employee)
        response = self.client.get(reverse("ticket-detail", args=[other_ticket.ticket_id]))
        self.assertIn(response.status_code, {status.HTTP_403_FORBIDDEN, status.HTTP_404_NOT_FOUND})

    def test_only_admin_can_assign(self):
        self.client.force_authenticate(self.employee)
        response = self.client.post(
            reverse("ticket-assign", args=[self.ticket.ticket_id]),
            {"agent": self.agent.id}, format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(self.admin)
        response = self.client.post(
            reverse("ticket-assign", args=[self.ticket.ticket_id]),
            {"agent": self.agent.id}, format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.ticket.refresh_from_db()
        self.assertEqual(self.ticket.assigned_to, self.agent)
        self.assertEqual(self.ticket.status, Ticket.Status.ASSIGNED)

    def test_agent_can_resolve_assigned_ticket(self):
        self.ticket.assigned_to = self.agent
        self.ticket.status = Ticket.Status.ASSIGNED
        self.ticket.save()
        self.client.force_authenticate(self.agent)
        response = self.client.post(
            reverse("ticket-resolve", args=[self.ticket.ticket_id]),
            {"resolution_notes": "Replaced power adapter."}, format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.ticket.refresh_from_db()
        self.assertEqual(self.ticket.status, Ticket.Status.RESOLVED)
        self.assertIsNotNone(self.ticket.resolved_at)
        self.assertTrue(self.ticket.history.filter(action="resolved").exists())

    def test_other_agent_cannot_resolve(self):
        self.ticket.assigned_to = self.agent
        self.ticket.status = Ticket.Status.ASSIGNED
        self.ticket.save()
        self.client.force_authenticate(self.other_agent)
        response = self.client.post(
            reverse("ticket-resolve", args=[self.ticket.ticket_id]),
            {"resolution_notes": "Trying to resolve."}, format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_invalid_status_transition_rejected(self):
        self.client.force_authenticate(self.agent)
        self.ticket.assigned_to = self.agent
        self.ticket.status = Ticket.Status.OPEN
        self.ticket.save()
        response = self.client.patch(
            reverse("ticket-detail", args=[self.ticket.ticket_id]),
            {"status": "resolved"}, format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_employee_cannot_change_priority(self):
        self.client.force_authenticate(self.employee)
        response = self.client.patch(
            reverse("ticket-detail", args=[self.ticket.ticket_id]),
            {"priority": "critical"}, format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_employee_can_reopen_resolved_ticket(self):
        self.ticket.status = Ticket.Status.RESOLVED
        self.ticket.save()
        self.client.force_authenticate(self.employee)
        response = self.client.post(
            reverse("ticket-reopen", args=[self.ticket.ticket_id]),
            {"reason": "Issue returned."}, format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.ticket.refresh_from_db()
        self.assertEqual(self.ticket.status, Ticket.Status.OPEN)
        self.assertEqual(self.ticket.reopen_count, 1)

    def test_comments_are_visible_only_to_authorized_users(self):
        self.client.force_authenticate(self.employee)
        response = self.client.post(
            reverse("ticket-comments", args=[self.ticket.ticket_id]),
            {"body": "Adding more detail."}, format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        self.client.force_authenticate(self.other_employee)
        response = self.client.get(reverse("ticket-comments", args=[self.ticket.ticket_id]))
        self.assertIn(response.status_code, {status.HTTP_403_FORBIDDEN, status.HTTP_404_NOT_FOUND})

    def test_employee_cannot_create_internal_comment(self):
        self.client.force_authenticate(self.employee)
        response = self.client.post(
            reverse("ticket-comments", args=[self.ticket.ticket_id]),
            {"body": "Internal only", "is_internal": True}, format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_internal_note_body_is_hidden_from_employee(self):
        self.ticket.assigned_to = self.agent
        self.ticket.status = Ticket.Status.ASSIGNED
        self.ticket.save()
        self.client.force_authenticate(self.agent)
        response = self.client.post(
            reverse("ticket-comments", args=[self.ticket.ticket_id]),
            {"body": "Secret internal diagnosis", "is_internal": True},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        self.client.force_authenticate(self.employee)
        comments = self.client.get(
            reverse("ticket-comments", args=[self.ticket.ticket_id])
        )
        self.assertNotIn(
            "Secret internal diagnosis",
            " ".join(item["body"] for item in comments.data),
        )
        history = self.client.get(
            reverse("ticket-history", args=[self.ticket.ticket_id])
        )
        descriptions = " ".join(item["description"] for item in history.data)
        self.assertNotIn("Secret internal diagnosis", descriptions)
        self.assertIn("Internal note added", descriptions)

    def test_employee_cannot_delete_ticket(self):
        self.client.force_authenticate(self.employee)
        response = self.client.delete(reverse("ticket-detail", args=[self.ticket.ticket_id]))
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertTrue(Ticket.objects.filter(pk=self.ticket.pk).exists())

    def test_admin_can_delete_ticket(self):
        self.client.force_authenticate(self.admin)
        response = self.client.delete(reverse("ticket-detail", args=[self.ticket.ticket_id]))
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Ticket.objects.filter(pk=self.ticket.pk).exists())

    def test_invalid_numeric_filter_returns_empty_list(self):
        self.client.force_authenticate(self.employee)
        response = self.client.get(reverse("ticket-list"), {"assigned_to": "not-a-number"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["results"], [])

    def test_agent_cannot_reassign_ticket_through_patch(self):
        self.ticket.assigned_to = self.agent
        self.ticket.status = Ticket.Status.ASSIGNED
        self.ticket.save()
        self.client.force_authenticate(self.agent)
        response = self.client.patch(
            reverse("ticket-detail", args=[self.ticket.ticket_id]),
            {"assigned_to": self.other_agent.id},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.ticket.refresh_from_db()
        self.assertEqual(self.ticket.assigned_to, self.agent)

    def test_accept_rejects_closed_ticket(self):
        self.ticket.assigned_to = self.agent
        self.ticket.status = Ticket.Status.CLOSED
        self.ticket.save()
        self.client.force_authenticate(self.agent)
        response = self.client.post(reverse("ticket-accept", args=[self.ticket.ticket_id]))
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_resolve_rejects_open_ticket(self):
        self.ticket.assigned_to = self.agent
        self.ticket.status = Ticket.Status.OPEN
        self.ticket.save()
        self.client.force_authenticate(self.agent)
        response = self.client.post(
            reverse("ticket-resolve", args=[self.ticket.ticket_id]),
            {"resolution_notes": "Trying to skip the workflow."},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_close_requires_resolved_ticket(self):
        self.ticket.assigned_to = self.agent
        self.ticket.status = Ticket.Status.OPEN
        self.ticket.save()
        self.client.force_authenticate(self.agent)
        response = self.client.post(reverse("ticket-close", args=[self.ticket.ticket_id]))
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class SeedDemoCommandTests(APITestCase):
    def test_seed_demo_is_idempotent(self):
        output = StringIO()
        call_command("seed_demo", stdout=output)
        first_count = Ticket.objects.count()
        call_command("seed_demo", stdout=output)

        self.assertEqual(Ticket.objects.count(), first_count)
        self.assertEqual(first_count, 6)
