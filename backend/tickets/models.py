from django.db import models, transaction

from accounts.models import CustomUser


class Ticket(models.Model):
    class Category(models.TextChoices):
        HARDWARE = "hardware", "Hardware"
        SOFTWARE = "software", "Software"
        NETWORK = "network", "Network"
        WIFI = "wifi", "Wi-Fi"
        EMAIL_ACCOUNT = "email_account", "Email and Account Access"
        SECURITY = "security", "Security"
        OTHER = "other", "Other"

    class Priority(models.TextChoices):
        LOW = "low", "Low"
        MEDIUM = "medium", "Medium"
        HIGH = "high", "High"
        CRITICAL = "critical", "Critical"

    class Status(models.TextChoices):
        OPEN = "open", "Open"
        ASSIGNED = "assigned", "Assigned"
        IN_PROGRESS = "in_progress", "In Progress"
        PENDING = "pending", "Pending"
        RESOLVED = "resolved", "Resolved"
        CLOSED = "closed", "Closed"

    ticket_id = models.CharField(max_length=20, unique=True, editable=False, db_index=True)
    title = models.CharField(max_length=200)
    description = models.TextField()
    category = models.CharField(max_length=30, choices=Category.choices)
    priority = models.CharField(max_length=20, choices=Priority.choices, default=Priority.MEDIUM)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.OPEN, db_index=True)
    created_by = models.ForeignKey(
        CustomUser, on_delete=models.PROTECT, related_name="tickets_created"
    )
    assigned_to = models.ForeignKey(
        CustomUser,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="tickets_assigned",
        limit_choices_to={"role__in": [CustomUser.Role.AGENT, CustomUser.Role.ADMIN]},
    )
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)
    resolution_notes = models.TextField(blank=True)
    resolved_at = models.DateTimeField(null=True, blank=True)
    closed_at = models.DateTimeField(null=True, blank=True)
    reopen_count = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status", "priority"]),
            models.Index(fields=["created_by", "status"]),
            models.Index(fields=["assigned_to", "status"]),
            models.Index(fields=["category", "created_at"]),
        ]

    def __str__(self):
        return f"{self.ticket_id} - {self.title}"

    def save(self, *args, **kwargs):
        if not self.ticket_id:
            # ``select_for_update`` is only valid inside a transaction on
            # PostgreSQL/Supabase. Wrapping the allocation in an atomic block
            # keeps concurrent ticket creations from receiving the same ID.
            db_alias = kwargs.get("using") or self._state.db or "default"
            with transaction.atomic(using=db_alias):
                last = (
                    Ticket.objects.using(db_alias)
                    .select_for_update()
                    .order_by("id")
                    .last()
                )
                next_number = (
                    1001 if last is None else int(last.ticket_id.split("-")[-1]) + 1
                )
                self.ticket_id = f"TKT-{next_number}"
                super().save(*args, **kwargs)
            return
        super().save(*args, **kwargs)

    @property
    def is_resolved(self):
        return self.status in {self.Status.RESOLVED, self.Status.CLOSED}

    def can_be_reopened_by(self, user):
        return self.created_by_id == user.id and self.status in {
            self.Status.RESOLVED,
            self.Status.CLOSED,
        }


class TicketAssignment(models.Model):
    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name="assignments")
    agent = models.ForeignKey(
        CustomUser, on_delete=models.PROTECT, related_name="ticket_assignments"
    )
    assigned_by = models.ForeignKey(
        CustomUser, on_delete=models.PROTECT, related_name="assignments_made"
    )
    assigned_at = models.DateTimeField(auto_now_add=True)
    unassigned_at = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["-assigned_at"]
        indexes = [models.Index(fields=["ticket", "is_active"])]

    def __str__(self):
        return f"{self.ticket.ticket_id} -> {self.agent.email}"


class TicketHistory(models.Model):
    class Action(models.TextChoices):
        CREATED = "created", "Ticket created"
        STATUS_CHANGED = "status_changed", "Status changed"
        PRIORITY_CHANGED = "priority_changed", "Priority changed"
        ASSIGNED = "assigned", "Agent assigned"
        UNASSIGNED = "unassigned", "Agent unassigned"
        RESOLUTION_UPDATED = "resolution_updated", "Resolution updated"
        RESOLVED = "resolved", "Ticket resolved"
        CLOSED = "closed", "Ticket closed"
        REOPENED = "reopened", "Ticket reopened"
        COMMENTED = "commented", "Comment added"
        UPDATED = "updated", "Ticket updated"

    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name="history")
    action = models.CharField(max_length=30, choices=Action.choices)
    performed_by = models.ForeignKey(
        CustomUser, on_delete=models.PROTECT, related_name="ticket_actions"
    )
    description = models.TextField(blank=True)
    old_value = models.CharField(max_length=100, blank=True)
    new_value = models.CharField(max_length=100, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["ticket", "created_at"])]

    def __str__(self):
        return f"{self.ticket.ticket_id}: {self.get_action_display()}"

    @classmethod
    def record(cls, ticket, actor, action, description="", old_value="", new_value=""):
        return cls.objects.create(
            ticket=ticket,
            performed_by=actor,
            action=action,
            description=description,
            old_value=str(old_value or ""),
            new_value=str(new_value or ""),
        )
