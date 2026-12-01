"""Read-only aggregations for the dashboard and the statistics page."""

from datetime import timedelta

from django.db.models import Avg, Count, DurationField, ExpressionWrapper, F, Q
from django.db.models.functions import TruncDate
from django.utils import timezone

from apps.distribution.models import TicketAssignment
from apps.employees.models import Employee
from apps.tickets.models import Ticket

STATUS_BADGES = {
    Ticket.Status.NEW: "secondary",
    Ticket.Status.ASSIGNED: "primary",
    Ticket.Status.IN_PROGRESS: "info",
    Ticket.Status.RESOLVED: "success",
    Ticket.Status.CLOSED: "dark",
    Ticket.Status.CANCELLED: "danger",
}

STATUS_COLORS = {
    Ticket.Status.NEW: "#6c757d",
    Ticket.Status.ASSIGNED: "#0d6efd",
    Ticket.Status.IN_PROGRESS: "#0dcaf0",
    Ticket.Status.RESOLVED: "#198754",
    Ticket.Status.CLOSED: "#212529",
    Ticket.Status.CANCELLED: "#dc3545",
}

PRIORITY_BADGES = {
    Ticket.Priority.LOW: "secondary",
    Ticket.Priority.NORMAL: "info",
    Ticket.Priority.HIGH: "warning",
    Ticket.Priority.CRITICAL: "danger",
}


def ticket_metrics(tickets) -> dict:
    """Counters used on the dashboard cards."""
    return tickets.aggregate(
        total=Count("id"),
        new=Count("id", filter=Q(status=Ticket.Status.NEW)),
        open=Count("id", filter=Q(status__in=Ticket.OPEN_STATUSES)),
        resolved=Count("id", filter=Q(status=Ticket.Status.RESOLVED)),
        closed=Count("id", filter=Q(status=Ticket.Status.CLOSED)),
        cancelled=Count("id", filter=Q(status=Ticket.Status.CANCELLED)),
    )


def status_breakdown(tickets) -> list[dict]:
    counts = dict(tickets.values_list("status").annotate(count=Count("id")))
    total = sum(counts.values()) or 1

    rows = []
    for status in Ticket.Status:
        count = counts.get(status.value, 0)
        rows.append(
            {
                "value": status.value,
                "label": status.label,
                "count": count,
                "percent": round(count * 100 / total),
                "badge": STATUS_BADGES[status],
                "color": STATUS_COLORS[status],
            }
        )
    return rows


def priority_breakdown(tickets) -> list[dict]:
    counts = dict(tickets.values_list("priority").annotate(count=Count("id")))
    return [
        {
            "value": priority.value,
            "label": priority.label,
            "count": counts.get(priority.value, 0),
            "badge": PRIORITY_BADGES[priority],
        }
        for priority in Ticket.Priority
    ]


def daily_created(tickets, days: int = 7) -> list[dict]:
    """Ticket creation counts for the last ``days`` calendar days."""
    today = timezone.localdate()
    start = today - timedelta(days=days - 1)
    rows = (
        tickets.filter(created_at__date__gte=start)
        .annotate(day=TruncDate("created_at"))
        .values("day")
        .annotate(count=Count("id"))
    )
    counts = {row["day"]: row["count"] for row in rows}

    return [
        {
            "date": start + timedelta(days=offset),
            "label": (start + timedelta(days=offset)).strftime("%d.%m"),
            "count": counts.get(start + timedelta(days=offset), 0),
        }
        for offset in range(days)
    ]


def average_resolution_time(tickets):
    expression = ExpressionWrapper(
        F("closed_at") - F("created_at"),
        output_field=DurationField(),
    )
    return tickets.filter(closed_at__isnull=False).aggregate(avg=Avg(expression))["avg"]


def format_duration(value) -> str:
    if value is None:
        return "—"
    total_minutes = max(int(value.total_seconds() // 60), 0)
    hours, minutes = divmod(total_minutes, 60)
    if hours:
        return f"{hours} ч {minutes} мин"
    return f"{minutes} мин"


def assignment_summary() -> dict:
    return TicketAssignment.objects.aggregate(
        total=Count("id"),
        auto=Count("id", filter=Q(method=TicketAssignment.Method.AUTO)),
        manual=Count("id", filter=Q(method=TicketAssignment.Method.MANUAL)),
        active=Count("id", filter=Q(released_at__isnull=True)),
    )


def employee_load_all():
    """Every employee with the number of open tickets, for the stats table."""
    return (
        Employee.objects.select_related("user")
        .annotate(
            open_tickets=Count(
                "tickets",
                filter=Q(tickets__status__in=Ticket.OPEN_STATUSES),
            )
        )
        .order_by("-open_tickets", "user__username")
    )
