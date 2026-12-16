from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import CustomUser
from comments.models import TicketComment
from notifications.models import Notification
from tickets.models import Ticket, TicketAssignment, TicketHistory


DEMO_PASSWORD = "DemoPass123!"


class Command(BaseCommand):
    help = "Seed demo users, tickets, comments, assignments, and history for local evaluation."

    @transaction.atomic
    def handle(self, *args, **options):
        users = {
            "admin": self._user(
                "admin@helpdesk.local", "Avery Admin", "admin", "IT Operations"
            ),
            "agent": self._user(
                "agent@helpdesk.local", "Morgan Agent", "agent", "IT Support"
            ),
            "agent2": self._user(
                "agent2@helpdesk.local", "Riley Technician", "agent", "IT Support"
            ),
            "employee": self._user(
                "employee@helpdesk.local", "Jordan Employee", "employee", "Finance"
            ),
            "employee2": self._user(
                "employee2@helpdesk.local", "Casey Colleague", "employee", "Sales"
            ),
        }

        tickets = [
            {
                "title": "Laptop will not power on",
                "description": "My work laptop does not start after the latest update. The charging light is on but the screen stays black.",
                "category": Ticket.Category.HARDWARE,
                "priority": Ticket.Priority.HIGH,
                "status": Ticket.Status.IN_PROGRESS,
                "created_by": users["employee"],
                "assigned_to": users["agent"],
            },
            {
                "title": "Cannot connect to office Wi-Fi",
                "description": "Wi-Fi keeps disconnecting on the third floor. Other colleagues nearby are also affected.",
                "category": Ticket.Category.WIFI,
                "priority": Ticket.Priority.CRITICAL,
                "status": Ticket.Status.ASSIGNED,
                "created_by": users["employee2"],
                "assigned_to": users["agent2"],
            },
            {
                "title": "Outlook not receiving new email",
                "description": "Mail stopped syncing this morning. Webmail works but the desktop client shows no new messages.",
                "category": Ticket.Category.EMAIL_ACCOUNT,
                "priority": Ticket.Priority.MEDIUM,
                "status": Ticket.Status.RESOLVED,
                "created_by": users["employee"],
                "assigned_to": users["agent"],
                "resolution_notes": "Recreated the Outlook profile and re-synced the mailbox cache.",
            },
            {
                "title": "Request access to finance shared drive",
                "description": "I need read/write access to the Finance Reports folder for month-end reporting.",
                "category": Ticket.Category.EMAIL_ACCOUNT,
                "priority": Ticket.Priority.LOW,
                "status": Ticket.Status.OPEN,
                "created_by": users["employee2"],
            },
            {
                "title": "Suspicious login alert",
                "description": "I received an alert about a login attempt from an unknown country. Please investigate.",
                "category": Ticket.Category.SECURITY,
                "priority": Ticket.Priority.CRITICAL,
                "status": Ticket.Status.PENDING,
                "created_by": users["employee"],
                "assigned_to": users["agent2"],
            },
            {
                "title": "Install design software",
                "description": "Please install the approved design suite on my workstation for an upcoming project.",
                "category": Ticket.Category.SOFTWARE,
                "priority": Ticket.Priority.MEDIUM,
                "status": Ticket.Status.ASSIGNED,
                "created_by": users["employee2"],
                "assigned_to": users["agent"],
            },
        ]

        created = 0
        skipped = 0
        for data in tickets:
            assigned_to = data.get("assigned_to")
            # The command is safe to run repeatedly: demo tickets are matched
            # by title and creator so a second run never duplicates the data.
            ticket = Ticket.objects.filter(
                title=data["title"], created_by=data["created_by"]
            ).first()
            if ticket:
                skipped += 1
                continue

            status = data["status"]
            ticket = Ticket.objects.create(
                title=data["title"],
                description=data["description"],
                category=data["category"],
                priority=data["priority"],
                status=status,
                created_by=data["created_by"],
                assigned_to=assigned_to,
                resolution_notes=data.get("resolution_notes", ""),
                resolved_at=(
                    timezone.now()
                    if status in {Ticket.Status.RESOLVED, Ticket.Status.CLOSED}
                    else None
                ),
            )
            TicketHistory.record(
                ticket, ticket.created_by, TicketHistory.Action.CREATED,
                f"Ticket {ticket.ticket_id} created",
            )
            if assigned_to:
                TicketAssignment.objects.create(
                    ticket=ticket, agent=assigned_to, assigned_by=users["admin"]
                )
                TicketHistory.record(
                    ticket, users["admin"], TicketHistory.Action.ASSIGNED,
                    f"Assigned to {assigned_to.full_name}", "", assigned_to.email,
                )
            TicketComment.objects.create(
                ticket=ticket,
                author=ticket.created_by,
                body="Adding a little more context: this started earlier today and is blocking my work.",
            )
            if assigned_to:
                TicketComment.objects.create(
                    ticket=ticket,
                    author=assigned_to,
                    body="Thanks for reporting this. I am investigating and will update you shortly.",
                )
            created += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Seeded {len(users)} users, created {created} tickets, "
                f"skipped {skipped} existing tickets."
            )
        )
        self.stdout.write("Demo credentials (password: DemoPass123!):")
        for key, user in users.items():
            self.stdout.write(f"  {key:10} {user.email}")

    def _user(self, email, full_name, role, department):
        user, created = CustomUser.objects.get_or_create(
            email=email,
            defaults={"full_name": full_name, "role": role, "department": department},
        )
        if created:
            user.set_password(DEMO_PASSWORD)
            user.save()
        return user
