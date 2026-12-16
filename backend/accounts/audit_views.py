from django.db.models import Q
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema

from config.pagination import StandardResultsSetPagination
from tickets.models import TicketHistory

from .permissions import IsAdmin


class AuditLogView(APIView):
    permission_classes = [IsAuthenticated, IsAdmin]

    @extend_schema(responses=OpenApiTypes.OBJECT)
    def get(self, request):
        queryset = TicketHistory.objects.select_related(
            "ticket", "performed_by"
        ).order_by("-created_at")

        params = request.query_params
        if params.get("action"):
            queryset = queryset.filter(action=params["action"])
        if params.get("search"):
            search = params["search"]
            queryset = queryset.filter(
                Q(ticket__ticket_id__icontains=search)
                | Q(ticket__title__icontains=search)
                | Q(performed_by__email__icontains=search)
            )

        paginator = StandardResultsSetPagination()
        page = paginator.paginate_queryset(queryset, request, self)
        results = [
            {
                "id": entry.id,
                "ticket_id": entry.ticket.ticket_id,
                "ticket_title": entry.ticket.title,
                "action": entry.action,
                "action_display": entry.get_action_display(),
                "description": entry.description,
                "old_value": entry.old_value,
                "new_value": entry.new_value,
                "performed_by": {
                    "id": entry.performed_by_id,
                    "full_name": entry.performed_by.full_name,
                    "email": entry.performed_by.email,
                    "role": entry.performed_by.role,
                },
                "created_at": entry.created_at,
            }
            for entry in page
        ]
        return Response(
            {
                "count": paginator.page.paginator.count,
                "next": paginator.get_next_link(),
                "previous": paginator.get_previous_link(),
                "results": results,
            }
        )
