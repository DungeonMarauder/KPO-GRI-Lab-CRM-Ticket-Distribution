from django.db.models import Count, Q, QuerySet

from apps.accounts.models import User
from apps.distribution.models import TicketAssignment
from apps.employees.models import Employee
from apps.tickets.models import Ticket


def employee_workload() -> QuerySet[Employee]:
    """Available employees annotated with their current open ticket count."""
    return (
        Employee.objects.filter(
            status=Employee.Status.ACTIVE,
            can_receive_tickets=True,
            user__is_active=True,
        )
        .select_related("user")
        .annotate(
            open_tickets=Count(
                "tickets",
                filter=Q(tickets__status__in=Ticket.OPEN_STATUSES),
            )
        )
        .order_by("open_tickets", "user__username")
    )


def assignment_history(
    user,
    *,
    employee_id: int | None = None,
    method: str = "",
) -> QuerySet[TicketAssignment]:
    queryset = TicketAssignment.objects.select_related(
        "ticket",
        "employee__user",
        "assigned_by",
    )
    if not (user.is_superuser or user.role in (User.Role.ADMIN, User.Role.MANAGER)):
        queryset = queryset.filter(employee__user=user)
    if employee_id:
        queryset = queryset.filter(employee_id=employee_id)
    if method in TicketAssignment.Method.values:
        queryset = queryset.filter(method=method)
    return queryset.order_by("-assigned_at")
