from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from tickets.models import Ticket
from notifications.services import notify
from tickets.models import TicketHistory
from tickets.permissions import CanViewTicket
from tickets.querysets import visible_tickets

from .models import TicketComment
from .serializers import TicketCommentSerializer


class TicketCommentListCreateView(APIView):
    permission_classes = [IsAuthenticated, CanViewTicket]
    serializer_class = TicketCommentSerializer

    def get_ticket(self, ticket_id):
        ticket = get_object_or_404(Ticket, ticket_id=ticket_id)
        self.check_object_permissions(self.request, ticket)
        return ticket

    def get_queryset(self, ticket):
        queryset = ticket.comments.select_related("author")
        if self.request.user.role == "employee":
            queryset = queryset.filter(is_internal=False)
        return queryset

    def get(self, request, ticket_id):
        ticket = self.get_ticket(ticket_id)
        serializer = TicketCommentSerializer(self.get_queryset(ticket), many=True)
        return Response(serializer.data)

    def post(self, request, ticket_id):
        ticket = self.get_ticket(ticket_id)
        serializer = TicketCommentSerializer(
            data=request.data, context={"request": request, "ticket": ticket}
        )
        serializer.is_valid(raise_exception=True)
        comment = serializer.save()
        # Internal notes must never leak back to employees through the ticket
        # history endpoint, so only public comments keep a body excerpt.
        history_description = (
            "Internal note added" if comment.is_internal else "Comment added"
        )
        TicketHistory.record(
            ticket, request.user, TicketHistory.Action.COMMENTED,
            history_description, "", "" if comment.is_internal else comment.body[:100],
        )
        recipient = (
            ticket.assigned_to if comment.author_id != ticket.assigned_to_id
            else ticket.created_by
        )
        if comment.is_internal:
            recipient = None
        notify(
            recipient, ticket, "new_comment",
            f"New comment on {ticket.ticket_id}", comment.body[:200],
        )
        return Response(TicketCommentSerializer(comment).data, status=status.HTTP_201_CREATED)
