from django.urls import path

from .views import AdminDashboardView, AgentDashboardView, EmployeeDashboardView

urlpatterns = [
    path("employee/", EmployeeDashboardView.as_view(), name="dashboard-employee"),
    path("agent/", AgentDashboardView.as_view(), name="dashboard-agent"),
    path("admin/", AdminDashboardView.as_view(), name="dashboard-admin"),
]
