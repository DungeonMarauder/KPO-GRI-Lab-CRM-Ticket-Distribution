from django.contrib import admin

from apps.employees.models import Employee


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "position",
        "status",
        "can_receive_tickets",
        "max_open_tickets",
        "last_assigned_at",
    )
    list_filter = ("status", "can_receive_tickets")
    search_fields = ("user__username", "user__first_name", "user__last_name", "position")
    autocomplete_fields = ("user",)
