from datetime import timedelta

from django.db.models import Count, Q
from django.db.models.functions import TruncMonth
from django.utils import timezone

from accounts.models import CustomUser
from tickets.models import Ticket


def ticket_stats(queryset):
    stats = queryset.aggregate(
        total=Count("id"),
        open=Count("id", filter=Q(status=Ticket.Status.OPEN)),
        assigned=Count("id", filter=Q(status=Ticket.Status.ASSIGNED)),
        in_progress=Count("id", filter=Q(status=Ticket.Status.IN_PROGRESS)),
        pending=Count("id", filter=Q(status=Ticket.Status.PENDING)),
        resolved=Count("id", filter=Q(status=Ticket.Status.RESOLVED)),
        closed=Count("id", filter=Q(status=Ticket.Status.CLOSED)),
        critical=Count("id", filter=Q(priority=Ticket.Priority.CRITICAL)),
    )
    return {key: value or 0 for key, value in stats.items()}


def ticket_charts(queryset):
    status_rows = queryset.values("status").annotate(count=Count("id")).order_by("status")
    priority_rows = queryset.values("priority").annotate(count=Count("id")).order_by("priority")
    category_rows = queryset.values("category").annotate(count=Count("id")).order_by("category")

    start = timezone.now() - timedelta(days=365)
    monthly_rows = (
        queryset.filter(created_at__gte=start)
        .annotate(month=TruncMonth("created_at"))
        .values("month")
        .annotate(count=Count("id"))
        .order_by("month")
    )

    status_labels = dict(Ticket.Status.choices)
    priority_labels = dict(Ticket.Priority.choices)
    category_labels = dict(Ticket.Category.choices)

    return {
        "by_status": [
            {"name": status_labels.get(row["status"], row["status"]), "value": row["count"]}
            for row in status_rows
        ],
        "by_priority": [
            {"name": priority_labels.get(row["priority"], row["priority"]), "value": row["count"]}
            for row in priority_rows
        ],
        "by_category": [
            {"name": category_labels.get(row["category"], row["category"]), "value": row["count"]}
            for row in category_rows
        ],
        "monthly_trends": [
            {"month": row["month"].strftime("%b %Y") if row["month"] else "", "count": row["count"]}
            for row in monthly_rows
        ],
    }


def agent_workload():
    agents = CustomUser.objects.filter(role__in=["agent", "admin"], is_active=True).annotate(
        total_assigned=Count("tickets_assigned"),
        active_tickets=Count(
            "tickets_assigned",
            filter=Q(tickets_assigned__status__in=["assigned", "in_progress", "pending"]),
        ),
        resolved_tickets=Count(
            "tickets_assigned",
            filter=Q(tickets_assigned__status__in=["resolved", "closed"]),
        ),
    )
    return [
        {
            "id": agent.id,
            "name": agent.full_name or agent.email,
            "email": agent.email,
            "role": agent.role,
            "total_assigned": agent.total_assigned,
            "active_tickets": agent.active_tickets,
            "resolved_tickets": agent.resolved_tickets,
        }
        for agent in agents
    ]
