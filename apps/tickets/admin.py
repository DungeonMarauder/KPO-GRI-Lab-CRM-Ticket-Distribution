from django.contrib import admin

from apps.tickets.models import Ticket


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = (
        "number",
        "subject",
        "client",
        "assignee",
        "status",
        "priority",
        "created_at",
    )
    list_filter = ("status", "priority", "source", "assignee")
    search_fields = ("number", "subject", "client__name")
    readonly_fields = ("number", "created_at", "updated_at", "closed_at")
    autocomplete_fields = ("client", "assignee")
