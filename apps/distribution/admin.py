from django.contrib import admin

from apps.distribution.models import TicketAssignment


@admin.register(TicketAssignment)
class TicketAssignmentAdmin(admin.ModelAdmin):
    list_display = (
        "ticket",
        "employee",
        "method",
        "assigned_by",
        "assigned_at",
        "released_at",
        "release_reason",
    )
    list_filter = ("method", "release_reason")
    search_fields = ("ticket__number", "employee__user__username")
    readonly_fields = (
        "ticket",
        "employee",
        "assigned_by",
        "method",
        "assigned_at",
        "released_at",
        "release_reason",
        "note",
    )

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
