from django.db.models import Q, QuerySet

from apps.accounts.models import User
from apps.tickets.models import Ticket

FULL_ACCESS_ROLES = (User.Role.ADMIN, User.Role.MANAGER)


def can_view_all_tickets(user) -> bool:
    return user.is_superuser or user.role in FULL_ACCESS_ROLES


def ticket_queryset_for(user) -> QuerySet[Ticket]:
    """Tickets visible to a user: everything for managers, own for operators."""
    queryset = Ticket.objects.select_related(
        "client",
        "assignee__user",
        "created_by",
    )
    if not can_view_all_tickets(user):
        queryset = queryset.filter(Q(assignee__user=user) | Q(created_by=user))
    return queryset


def ticket_list(
    user,
    *,
    search: str = "",
    status: str = "",
    priority: str = "",
) -> QuerySet[Ticket]:
    queryset = ticket_queryset_for(user).order_by("-created_at")
    if search:
        queryset = queryset.filter(
            Q(number__icontains=search)
            | Q(subject__icontains=search)
            | Q(client__name__icontains=search)
        )
    if status in Ticket.Status.values:
        queryset = queryset.filter(status=status)
    if priority in Ticket.Priority.values:
        queryset = queryset.filter(priority=priority)
    return queryset


def unassigned_tickets() -> QuerySet[Ticket]:
    return (
        Ticket.objects.filter(status=Ticket.Status.NEW)
        .select_related("client", "created_by")
        .order_by("created_at")
    )
