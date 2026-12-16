from rest_framework import serializers

from accounts.serializers import UserSummarySerializer
from tickets.models import Ticket

from .models import TicketComment


class TicketCommentSerializer(serializers.ModelSerializer):
    author_detail = UserSummarySerializer(source="author", read_only=True)

    class Meta:
        model = TicketComment
        fields = ["id", "ticket", "author", "author_detail", "body", "is_internal", "created_at", "updated_at"]
        read_only_fields = ["id", "ticket", "author", "created_at", "updated_at"]

    def validate(self, attrs):
        request = self.context["request"]
        user = request.user
        ticket = self.context["ticket"]
        if attrs.get("is_internal") and user.role == "employee":
            raise serializers.ValidationError({"is_internal": "Employees cannot create internal notes."})
        if ticket.status == Ticket.Status.CLOSED and user.role == "employee":
            raise serializers.ValidationError("Closed tickets do not accept employee comments.")
        return attrs

    def create(self, validated_data):
        request = self.context["request"]
        return TicketComment.objects.create(
            ticket=self.context["ticket"], author=request.user, **validated_data
        )
