from rest_framework.permissions import BasePermission


class CanViewTicket(BasePermission):
    def has_object_permission(self, request, view, obj):
        user = request.user
        return (
            user.role == "admin"
            or obj.created_by_id == user.id
            or (user.role == "agent" and (obj.assigned_to_id == user.id or obj.status in {"open", "assigned"}))
        )


class CanModifyTicket(BasePermission):
    def has_object_permission(self, request, view, obj):
        user = request.user
        if user.role == "admin":
            return True
        if user.role == "agent":
            return obj.assigned_to_id == user.id
        return obj.created_by_id == user.id and request.method in {"PATCH", "PUT"}
