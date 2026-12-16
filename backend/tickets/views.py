from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from accounts.models import CustomUser
from notifications.services import notify

from .models import Ticket, TicketAssignment, TicketHistory
from .permissions import CanModifyTicket, CanViewTicket
from .querysets import visible_tickets
from .serializers import (
    ALLOWED_TRANSITIONS,
    AssignTicketSerializer,
    ReopenTicketSerializer,
    ResolveTicketSerializer,
    TicketAssignmentSerializer,
    TicketCreateSerializer,
    TicketHistorySerializer,
    TicketSerializer,
)


class TicketViewSet(viewsets.ModelViewSet):
    """Role-aware ticket API with object-level access checks and history recording."""

    permission_classes = [IsAuthenticated, CanViewTicket]
    queryset = Ticket.objects.all()
    lookup_field = "ticket_id"
    search_fields = ["ticket_id", "title", "description"]
    ordering_fields = ["created_at", "updated_at", "priority", "status", "ticket_id"]
    ordering = ["-created_at"]

    def get_queryset(self):
        queryset = visible_tickets(self.request.user).distinct()

        params = self.request.query_params
        for field in ("status", "priority", "category", "assigned_to", "created_by"):
            value = params.get(field)
            if not value:
                continue
            if field in {"assigned_to", "created_by"} and not str(value).isdigit():
                return queryset.none()
            queryset = queryset.filter(**{field: value})
        if params.get("search"):
            search = params["search"]
            queryset = queryset.filter(
                Q(title__icontains=search)
                | Q(ticket_id__icontains=search)
                | Q(description__icontains=search)
            )
        ordering = params.get("ordering")
        if ordering in self.ordering_fields or (
            ordering and ordering.lstrip("-") in self.ordering_fields
        ):
            queryset = queryset.order_by(ordering)
        return queryset

    def get_serializer_class(self):
        if self.action == "create":
            return TicketCreateSerializer
        return TicketSerializer

    def perform_create(self, serializer):
        ticket = serializer.save()
        TicketHistory.record(
            ticket, self.request.user, TicketHistory.Action.CREATED,
            f"Ticket {ticket.ticket_id} created",
        )
        for admin in CustomUser.objects.filter(role=CustomUser.Role.ADMIN, is_active=True):
            notify(
                admin, ticket, "ticket_created",
                f"New ticket {ticket.ticket_id}", ticket.title,
            )
        assigned_agent = ticket.assigned_to
        if assigned_agent:
            notify(
                assigned_agent, ticket, "ticket_assigned",
                f"Ticket {ticket.ticket_id} assigned to you", ticket.title,
            )

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        return Response(serializer.data)

    def destroy(self, request, *args, **kwargs):
        if request.user.role != "admin":
            raise PermissionDenied("Only administrators can delete tickets.")
        instance = self.get_object()
        self.check_object_permissions(request, instance)
        return super().destroy(request, *args, **kwargs)

    def update(self, request, *args, **kwargs):
        instance = self.get_object()
        self.check_object_permissions(request, instance)
        user = request.user
        if user.role == "employee" and instance.created_by_id != user.id:
            raise PermissionDenied("You do not have access to this ticket.")
        if user.role == "employee":
            allowed = {"title", "description", "category"}
            if set(request.data.keys()) - allowed:
                raise PermissionDenied("Employees may only edit the title, description, and category.")
        elif user.role == "agent" and instance.assigned_to_id != user.id:
            raise PermissionDenied("You can only modify tickets assigned to you.")

        old_status = instance.status
        old_priority = instance.priority
        partial = kwargs.pop("partial", False)
        serializer = TicketSerializer(instance, data=request.data, partial=partial, context={"request": request})
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            updated = serializer.save()
            if updated.status != old_status:
                self._record_status_change(updated, user, old_status, updated.status)
            if updated.priority != old_priority:
                TicketHistory.record(
                    updated, user, TicketHistory.Action.PRIORITY_CHANGED,
                    "Priority changed", old_priority, updated.priority,
                )
                notify(
                    updated.created_by, updated, "status_changed",
                    f"Priority updated on {updated.ticket_id}",
                    f"Priority changed from {old_priority} to {updated.priority}.",
                )
        return Response(TicketSerializer(updated, context={"request": request}).data)

    def _record_status_change(self, ticket, actor, old_status, new_status):
        update_fields = ["status", "updated_at"]
        if new_status == Ticket.Status.RESOLVED:
            ticket.resolved_at = timezone.now()
            update_fields.append("resolved_at")
        if new_status == Ticket.Status.CLOSED:
            ticket.closed_at = timezone.now()
            update_fields.append("closed_at")
            if not ticket.resolved_at:
                ticket.resolved_at = timezone.now()
                update_fields.append("resolved_at")
        if new_status == Ticket.Status.OPEN:
            ticket.resolved_at = None
            ticket.closed_at = None
            update_fields.extend(["resolved_at", "closed_at"])
        if "closed_at" not in update_fields and ticket.closed_at and new_status != Ticket.Status.CLOSED:
            ticket.closed_at = None
            update_fields.append("closed_at")
        ticket.save(update_fields=list(dict.fromkeys(update_fields)))
        TicketHistory.record(
            ticket, actor, TicketHistory.Action.STATUS_CHANGED,
            f"Status changed from {old_status} to {new_status}", old_status, new_status,
        )
        notify(
            ticket.created_by, ticket, "status_changed",
            f"Ticket {ticket.ticket_id} is now {ticket.get_status_display()}",
            f"Status changed from {old_status} to {new_status}.",
        )

    @action(detail=True, methods=["post"], permission_classes=[IsAuthenticated])
    def assign(self, request, ticket_id=None):
        if request.user.role != "admin":
            raise PermissionDenied("Only administrators can assign tickets.")
        ticket = self.get_object()
        serializer = AssignTicketSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        agent = serializer.validated_data["agent"]
        if not agent.is_active or agent.is_deactivated:
            raise ValidationError({"agent": "This agent is not active."})
        with transaction.atomic():
            TicketAssignment.objects.filter(ticket=ticket, is_active=True).update(
                is_active=False, unassigned_at=timezone.now()
            )
            if ticket.assigned_to and ticket.assigned_to_id != agent.id:
                TicketHistory.record(
                    ticket, request.user, TicketHistory.Action.UNASSIGNED,
                    "Previous agent unassigned", ticket.assigned_to.email, agent.email,
                )
            ticket.assigned_to = agent
            if ticket.status == Ticket.Status.OPEN:
                ticket.status = Ticket.Status.ASSIGNED
            ticket.save()
            TicketAssignment.objects.create(ticket=ticket, agent=agent, assigned_by=request.user)
            TicketHistory.record(
                ticket, request.user, TicketHistory.Action.ASSIGNED,
                f"Assigned to {agent.full_name or agent.email}", "", agent.email,
            )
            notify(
                agent, ticket, "ticket_assigned",
                f"Ticket {ticket.ticket_id} assigned to you", ticket.title,
            )
            notify(
                ticket.created_by, ticket, "status_changed",
                f"Ticket {ticket.ticket_id} assigned to an agent",
                f"Assigned to {agent.full_name or agent.email}.",
            )
        return Response(TicketSerializer(ticket, context={"request": request}).data)

    @action(detail=True, methods=["post"])
    def accept(self, request, ticket_id=None):
        ticket = self.get_object()
        if request.user.role not in {"agent", "admin"}:
            raise PermissionDenied("Only agents can accept tickets.")
        if ticket.status not in {Ticket.Status.OPEN, Ticket.Status.ASSIGNED}:
            raise ValidationError("Only open or assigned tickets can be accepted.")
        if ticket.assigned_to_id not in {None, request.user.id}:
            raise PermissionDenied("This ticket is assigned to another agent.")
        with transaction.atomic():
            if not ticket.assigned_to_id:
                ticket.assigned_to = request.user
                TicketAssignment.objects.create(
                    ticket=ticket, agent=request.user, assigned_by=request.user
                )
            old_status = ticket.status
            ticket.status = Ticket.Status.IN_PROGRESS
            ticket.save()
            TicketHistory.record(
                ticket, request.user, TicketHistory.Action.STATUS_CHANGED,
                "Agent accepted the ticket", old_status, ticket.status,
            )
        return Response(TicketSerializer(ticket, context={"request": request}).data)

    @action(detail=True, methods=["post"])
    def resolve(self, request, ticket_id=None):
        ticket = self.get_object()
        if request.user.role not in {"agent", "admin"}:
            raise PermissionDenied("Only agents or administrators can resolve tickets.")
        if request.user.role == "agent" and ticket.assigned_to_id != request.user.id:
            raise PermissionDenied("You can only resolve tickets assigned to you.")
        if ticket.status not in {
            Ticket.Status.ASSIGNED,
            Ticket.Status.IN_PROGRESS,
            Ticket.Status.PENDING,
        }:
            raise ValidationError(
                "Only assigned, in-progress, or pending tickets can be resolved."
            )
        serializer = ResolveTicketSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        notes = serializer.validated_data["resolution_notes"]
        with transaction.atomic():
            old_status = ticket.status
            ticket.resolution_notes = notes
            ticket.status = Ticket.Status.RESOLVED
            ticket.resolved_at = timezone.now()
            ticket.save()
            TicketHistory.record(
                ticket, request.user, TicketHistory.Action.RESOLVED,
                notes, old_status, ticket.status,
            )
            notify(
                ticket.created_by, ticket, "ticket_resolved",
                f"Ticket {ticket.ticket_id} has been resolved", notes,
            )
        return Response(TicketSerializer(ticket, context={"request": request}).data)

    @action(detail=True, methods=["post"])
    def close(self, request, ticket_id=None):
        ticket = self.get_object()
        if request.user.role not in {"agent", "admin"}:
            raise PermissionDenied("Only agents or administrators can close tickets.")
        if request.user.role == "agent" and ticket.assigned_to_id != request.user.id:
            raise PermissionDenied("You can only close tickets assigned to you.")
        if ticket.status != Ticket.Status.RESOLVED:
            raise ValidationError("Only resolved tickets can be closed.")
        with transaction.atomic():
            old_status = ticket.status
            ticket.status = Ticket.Status.CLOSED
            ticket.closed_at = timezone.now()
            if not ticket.resolved_at:
                ticket.resolved_at = timezone.now()
            ticket.save()
            TicketHistory.record(
                ticket, request.user, TicketHistory.Action.CLOSED,
                "Ticket closed", old_status, ticket.status,
            )
            notify(
                ticket.created_by, ticket, "ticket_closed",
                f"Ticket {ticket.ticket_id} has been closed", ticket.title,
            )
        return Response(TicketSerializer(ticket, context={"request": request}).data)

    @action(detail=True, methods=["post"])
    def reopen(self, request, ticket_id=None):
        ticket = self.get_object()
        if ticket.created_by_id != request.user.id:
            raise PermissionDenied("Only the ticket creator can reopen this ticket.")
        if ticket.status not in {Ticket.Status.RESOLVED, Ticket.Status.CLOSED}:
            raise ValidationError("Only resolved or closed tickets can be reopened.")
        serializer = ReopenTicketSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        reason = serializer.validated_data.get("reason", "")
        with transaction.atomic():
            old_status = ticket.status
            ticket.status = Ticket.Status.OPEN
            ticket.resolved_at = None
            ticket.closed_at = None
            ticket.reopen_count += 1
            ticket.save()
            TicketHistory.record(
                ticket, request.user, TicketHistory.Action.REOPENED,
                reason or "Ticket reopened by employee", old_status, ticket.status,
            )
            if ticket.assigned_to:
                notify(
                    ticket.assigned_to, ticket, "ticket_reopened",
                    f"Ticket {ticket.ticket_id} was reopened", reason,
                )
        return Response(TicketSerializer(ticket, context={"request": request}).data)

    @action(detail=True, methods=["get"])
    def history(self, request, ticket_id=None):
        ticket = self.get_object()
        self.check_object_permissions(request, ticket)
        return Response(
            TicketHistorySerializer(
                ticket.history.select_related("performed_by"), many=True
            ).data
        )

    @action(detail=True, methods=["get"])
    def assignments(self, request, ticket_id=None):
        if request.user.role != "admin":
            raise PermissionDenied("Only administrators can view assignment history.")
        ticket = self.get_object()
        return Response(
            TicketAssignmentSerializer(
                ticket.assignments.select_related("agent", "assigned_by"), many=True
            ).data
        )
