from django.db.models import Q

from .models import Ticket


def visible_tickets(user):
    """Return the tickets ``user`` is allowed to see.

    Scoping the queryset (rather than only checking permissions after a global
    lookup) makes unauthorized and nonexistent tickets indistinguishable, so
    the API cannot be used to enumerate another user's ticket IDs.
    """
    queryset = Ticket.objects.select_related("created_by", "assigned_to")
    if user.role == "employee":
        return queryset.filter(created_by=user)
    if user.role == "agent":
        return queryset.filter(
            Q(assigned_to=user)
            | Q(status__in=[Ticket.Status.OPEN, Ticket.Status.ASSIGNED])
        )
    return queryset
