from rest_framework import serializers

from accounts.models import CustomUser
from accounts.serializers import UserSummarySerializer

from .models import Ticket, TicketAssignment, TicketHistory


ALLOWED_TRANSITIONS = {
    Ticket.Status.OPEN.value: {Ticket.Status.ASSIGNED.value, Ticket.Status.CLOSED.value},
    Ticket.Status.ASSIGNED.value: {
        Ticket.Status.IN_PROGRESS.value, Ticket.Status.PENDING.value, Ticket.Status.OPEN.value
    },
    Ticket.Status.IN_PROGRESS.value: {
        Ticket.Status.PENDING.value, Ticket.Status.RESOLVED.value, Ticket.Status.ASSIGNED.value
    },
    Ticket.Status.PENDING.value: {
        Ticket.Status.IN_PROGRESS.value, Ticket.Status.RESOLVED.value
    },
    Ticket.Status.RESOLVED.value: {Ticket.Status.CLOSED.value, Ticket.Status.OPEN.value},
    Ticket.Status.CLOSED.value: {Ticket.Status.OPEN.value},
}


class TicketSerializer(serializers.ModelSerializer):
    created_by_detail = UserSummarySerializer(source="created_by", read_only=True)
    assigned_to_detail = UserSummarySerializer(source="assigned_to", read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    priority_display = serializers.CharField(source="get_priority_display", read_only=True)
    category_display = serializers.CharField(source="get_category_display", read_only=True)
    # Assignment goes through the dedicated ``assign`` action so that the
    # assignment history and notifications cannot be bypassed by a PATCH.
    assigned_to = serializers.PrimaryKeyRelatedField(read_only=True)

    class Meta:
        model = Ticket
        fields = [
            "id", "ticket_id", "title", "description", "category", "category_display",
            "priority", "priority_display", "status", "status_display", "created_by",
            "created_by_detail", "assigned_to", "assigned_to_detail", "created_at",
            "updated_at", "resolution_notes", "resolved_at", "closed_at", "reopen_count",
        ]
        read_only_fields = [
            "id", "ticket_id", "created_by", "created_at", "updated_at", "resolved_at", "closed_at", "reopen_count",
        ]

    def validate(self, attrs):
        request = self.context.get("request")
        user = getattr(request, "user", None)
        instance = self.instance

        if instance and "status" in attrs and attrs["status"] != instance.status:
            new_status = attrs["status"]
            if user and user.role == "employee":
                raise serializers.ValidationError({"status": "Employees cannot change ticket status."})
            if str(new_status) not in ALLOWED_TRANSITIONS.get(str(instance.status), set()):
                raise serializers.ValidationError(
                    {"status": f"Cannot change status from {instance.status} to {new_status}."}
                )
            if new_status == Ticket.Status.RESOLVED and not attrs.get(
                "resolution_notes", instance.resolution_notes
            ):
                raise serializers.ValidationError(
                    {"resolution_notes": "Resolution notes are required before resolving a ticket."}
                )

        if instance and "priority" in attrs and user and user.role == "employee":
            raise serializers.ValidationError({"priority": "Employees cannot change ticket priority."})

        if instance and "assigned_to" in attrs and user and user.role != "admin":
            raise serializers.ValidationError({"assigned_to": "Only administrators can assign tickets."})

        if instance and "resolution_notes" in attrs and user and user.role == "employee":
            raise serializers.ValidationError({"resolution_notes": "Employees cannot edit resolution notes."})
        return attrs


class TicketCreateSerializer(serializers.ModelSerializer):
    title = serializers.CharField(min_length=5, max_length=200)
    description = serializers.CharField(min_length=20)

    class Meta:
        model = Ticket
        fields = ["id", "ticket_id", "title", "description", "category", "priority", "status", "created_at"]
        read_only_fields = ["id", "ticket_id", "status", "created_at"]

    def create(self, validated_data):
        request = self.context["request"]
        return Ticket.objects.create(created_by=request.user, **validated_data)


class AssignTicketSerializer(serializers.Serializer):
    agent = serializers.PrimaryKeyRelatedField(
        queryset=CustomUser.objects.filter(role__in=["agent", "admin"], is_active=True)
    )


class ResolveTicketSerializer(serializers.Serializer):
    resolution_notes = serializers.CharField(trim_whitespace=True)


class ReopenTicketSerializer(serializers.Serializer):
    reason = serializers.CharField(trim_whitespace=True, required=False, allow_blank=True)


class TicketHistorySerializer(serializers.ModelSerializer):
    performed_by_detail = UserSummarySerializer(source="performed_by", read_only=True)
    action_display = serializers.CharField(source="get_action_display", read_only=True)

    class Meta:
        model = TicketHistory
        fields = [
            "id", "action", "action_display", "description", "old_value", "new_value",
            "performed_by", "performed_by_detail", "created_at",
        ]


class TicketAssignmentSerializer(serializers.ModelSerializer):
    agent_detail = UserSummarySerializer(source="agent", read_only=True)
    assigned_by_detail = UserSummarySerializer(source="assigned_by", read_only=True)

    class Meta:
        model = TicketAssignment
        fields = ["id", "agent", "agent_detail", "assigned_by", "assigned_by_detail", "assigned_at", "is_active"]
