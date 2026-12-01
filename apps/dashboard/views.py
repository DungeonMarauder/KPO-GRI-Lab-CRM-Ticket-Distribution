from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import TemplateView

from apps.accounts.models import User
from apps.common.mixins import RoleRequiredMixin
from apps.dashboard.selectors import (
    assignment_summary,
    average_resolution_time,
    daily_created,
    employee_load_all,
    format_duration,
    priority_breakdown,
    status_breakdown,
    ticket_metrics,
)
from apps.distribution.selectors import employee_workload
from apps.tickets.selectors import can_view_all_tickets, ticket_queryset_for


class HomeView(LoginRequiredMixin, TemplateView):
    """Role-aware dashboard with key counters and recent tickets."""

    template_name = "dashboard/home.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        has_full_access = can_view_all_tickets(user)
        tickets = ticket_queryset_for(user)

        context.update(
            {
                "has_full_access": has_full_access,
                "metrics": ticket_metrics(tickets),
                "status_rows": status_breakdown(tickets),
                "recent_tickets": tickets.order_by("-created_at")[:6],
                "workload": employee_workload() if has_full_access else [],
            }
        )
        return context


class StatisticsView(RoleRequiredMixin, TemplateView):
    """Aggregated statistics for managers and administrators."""

    allowed_roles = (User.Role.ADMIN, User.Role.MANAGER)
    template_name = "dashboard/statistics.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        tickets = ticket_queryset_for(self.request.user)

        status_rows = status_breakdown(tickets)
        priority_rows = priority_breakdown(tickets)
        daily = daily_created(tickets)

        context.update(
            {
                "metrics": ticket_metrics(tickets),
                "status_rows": status_rows,
                "priority_rows": priority_rows,
                "daily": daily,
                "average_resolution": format_duration(average_resolution_time(tickets)),
                "assignments": assignment_summary(),
                "workload": employee_load_all(),
                "status_chart": {
                    "labels": [row["label"] for row in status_rows],
                    "counts": [row["count"] for row in status_rows],
                    "colors": [row["color"] for row in status_rows],
                },
                "priority_chart": {
                    "labels": [row["label"] for row in priority_rows],
                    "counts": [row["count"] for row in priority_rows],
                },
                "daily_chart": {
                    "labels": [row["label"] for row in daily],
                    "counts": [row["count"] for row in daily],
                },
            }
        )
        return context
