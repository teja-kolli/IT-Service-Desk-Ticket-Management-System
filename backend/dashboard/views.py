from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema

from accounts.models import CustomUser
from accounts.permissions import IsAdmin, IsAgentOrAdmin
from tickets.models import Ticket

from .analytics import agent_workload, ticket_charts, ticket_stats


class EmployeeDashboardView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(responses=OpenApiTypes.OBJECT)
    def get(self, request):
        queryset = Ticket.objects.filter(created_by=request.user)
        recent = queryset.select_related("assigned_to")[:5]
        recent_data = [
            {
                "ticket_id": ticket.ticket_id,
                "title": ticket.title,
                "status": ticket.status,
                "priority": ticket.priority,
                "created_at": ticket.created_at,
            }
            for ticket in recent
        ]
        return Response(
            {
                "stats": ticket_stats(queryset),
                "charts": ticket_charts(queryset),
                "recent_tickets": recent_data,
            }
        )


class AgentDashboardView(APIView):
    permission_classes = [IsAuthenticated, IsAgentOrAdmin]

    @extend_schema(responses=OpenApiTypes.OBJECT)
    def get(self, request):
        queryset = Ticket.objects.filter(assigned_to=request.user)
        if request.user.role == "admin":
            queryset = Ticket.objects.all()
        recent = queryset.select_related("created_by")[:5]
        recent_data = [
            {
                "ticket_id": ticket.ticket_id,
                "title": ticket.title,
                "status": ticket.status,
                "priority": ticket.priority,
                "created_at": ticket.created_at,
                "created_by": ticket.created_by.full_name or ticket.created_by.email,
            }
            for ticket in recent
        ]
        return Response(
            {
                "stats": ticket_stats(queryset),
                "charts": ticket_charts(queryset),
                "recent_tickets": recent_data,
                "workload": agent_workload() if request.user.role == "admin" else [],
            }
        )


class AdminDashboardView(APIView):
    permission_classes = [IsAuthenticated, IsAdmin]

    @extend_schema(responses=OpenApiTypes.OBJECT)
    def get(self, request):
        queryset = Ticket.objects.all()
        recent = queryset.select_related("created_by")[:5]
        recent_data = [
            {
                "ticket_id": ticket.ticket_id,
                "title": ticket.title,
                "status": ticket.status,
                "priority": ticket.priority,
                "created_at": ticket.created_at,
                "created_by": ticket.created_by.full_name or ticket.created_by.email,
            }
            for ticket in recent
        ]
        data = {
            "stats": ticket_stats(queryset),
            "charts": ticket_charts(queryset),
            "workload": agent_workload(),
            "users": {
                "total": CustomUser.objects.count(),
                "employees": CustomUser.objects.filter(role="employee").count(),
                "agents": CustomUser.objects.filter(role="agent").count(),
                "admins": CustomUser.objects.filter(role="admin").count(),
            },
            "recent_tickets": recent_data,
        }
        return Response(data)
