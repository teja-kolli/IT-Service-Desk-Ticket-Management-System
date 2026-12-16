from django.shortcuts import get_object_or_404
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Notification
from .serializers import NotificationSerializer


class NotificationListView(APIView):
    permission_classes = [IsAuthenticated]
    serializer_class = NotificationSerializer

    def get(self, request):
        queryset = Notification.objects.filter(recipient=request.user).select_related("ticket")
        unread_only = request.query_params.get("unread") == "true"
        if unread_only:
            queryset = queryset.filter(is_read=False)
        serializer = NotificationSerializer(queryset, many=True)
        return Response(
            {
                "unread_count": Notification.objects.filter(
                    recipient=request.user, is_read=False
                ).count(),
                "results": serializer.data,
            }
        )


class NotificationReadView(APIView):
    permission_classes = [IsAuthenticated]
    serializer_class = NotificationSerializer

    def patch(self, request, pk):
        notification = get_object_or_404(Notification, pk=pk, recipient=request.user)
        notification.is_read = True
        notification.save(update_fields=["is_read"])
        return Response(NotificationSerializer(notification).data)


class NotificationReadAllView(APIView):
    permission_classes = [IsAuthenticated]
    serializer_class = NotificationSerializer

    @extend_schema(responses=OpenApiTypes.OBJECT)
    def post(self, request):
        updated = Notification.objects.filter(recipient=request.user, is_read=False).update(is_read=True)
        return Response({"updated": updated, "message": "All notifications marked as read."}, status=status.HTTP_200_OK)
