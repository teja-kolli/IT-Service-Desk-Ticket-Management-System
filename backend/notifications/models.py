from django.db import models

from accounts.models import CustomUser
from tickets.models import Ticket


class Notification(models.Model):
    class Type(models.TextChoices):
        TICKET_CREATED = "ticket_created", "Ticket created"
        TICKET_ASSIGNED = "ticket_assigned", "Ticket assigned"
        STATUS_CHANGED = "status_changed", "Status changed"
        NEW_COMMENT = "new_comment", "New comment"
        TICKET_RESOLVED = "ticket_resolved", "Ticket resolved"
        TICKET_REOPENED = "ticket_reopened", "Ticket reopened"
        TICKET_CLOSED = "ticket_closed", "Ticket closed"

    recipient = models.ForeignKey(
        CustomUser, on_delete=models.CASCADE, related_name="notifications"
    )
    ticket = models.ForeignKey(
        Ticket, on_delete=models.CASCADE, related_name="notifications", null=True, blank=True
    )
    type = models.CharField(max_length=30, choices=Type.choices)
    title = models.CharField(max_length=200)
    message = models.TextField(blank=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["recipient", "is_read"])]

    def __str__(self):
        return f"{self.title} -> {self.recipient.email}"

    @classmethod
    def create_for(cls, recipient, ticket, notification_type, title, message=""):
        if not recipient:
            return None
        return cls.objects.create(
            recipient=recipient,
            ticket=ticket,
            type=notification_type,
            title=title,
            message=message,
        )
