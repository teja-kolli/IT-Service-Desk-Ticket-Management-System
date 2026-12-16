from django.urls import path

from .audit_views import AuditLogView
from .views import AdminAgentListView, AdminUserDetailView, AdminUserListCreateView

urlpatterns = [
    path("users/", AdminUserListCreateView.as_view(), name="admin-users"),
    path("users/<int:pk>/", AdminUserDetailView.as_view(), name="admin-user-detail"),
    path("agents/", AdminAgentListView.as_view(), name="admin-agents"),
    path("audit/", AuditLogView.as_view(), name="admin-audit"),
]
