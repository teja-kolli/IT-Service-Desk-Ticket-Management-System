from rest_framework import serializers

from .models import Notification


class NotificationSerializer(serializers.ModelSerializer):
    type_display = serializers.CharField(source="get_type_display", read_only=True)
    ticket_id_display = serializers.CharField(source="ticket.ticket_id", read_only=True)

    class Meta:
        model = Notification
        fields = [
            "id", "ticket", "ticket_id_display", "type", "type_display",
            "title", "message", "is_read", "created_at",
        ]
        read_only_fields = ["id", "ticket", "type", "title", "message", "created_at"]
