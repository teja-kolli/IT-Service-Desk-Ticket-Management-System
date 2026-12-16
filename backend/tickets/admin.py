from django.contrib import admin

from .models import Ticket, TicketAssignment, TicketHistory


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = ("ticket_id", "title", "category", "priority", "status", "created_by", "assigned_to", "created_at")
    list_filter = ("status", "priority", "category")
    search_fields = ("ticket_id", "title", "description", "created_by__email", "assigned_to__email")
    readonly_fields = ("ticket_id", "created_at", "updated_at")


@admin.register(TicketAssignment)
class TicketAssignmentAdmin(admin.ModelAdmin):
    list_display = ("ticket", "agent", "assigned_by", "assigned_at", "is_active")
    list_filter = ("is_active",)


@admin.register(TicketHistory)
class TicketHistoryAdmin(admin.ModelAdmin):
    list_display = ("ticket", "action", "performed_by", "created_at")
    list_filter = ("action",)
    search_fields = ("ticket__ticket_id",)
