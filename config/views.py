"""Project-level views that do not belong to a specific application."""

from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import TemplateView

from apps.accounts.models import User
from apps.clients.models import Client
from apps.employees.models import Employee
from apps.tickets.models import Ticket
from apps.tickets.selectors import ticket_queryset_for


class HomeView(LoginRequiredMixin, TemplateView):
    """Temporary dashboard until the dedicated dashboard app appears."""

    template_name = "home.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        has_full_access = user.is_superuser or user.role in (
            User.Role.ADMIN,
            User.Role.MANAGER,
        )

        tickets = ticket_queryset_for(user)

        context.update(
            {
                "employees_count": Employee.objects.count() if has_full_access else 0,
                "clients_count": Client.objects.count() if has_full_access else 0,
                "users_count": User.objects.count(),
                "tickets_count": tickets.count(),
                "open_tickets_count": tickets.filter(status__in=Ticket.OPEN_STATUSES).count(),
            }
        )
        return context
