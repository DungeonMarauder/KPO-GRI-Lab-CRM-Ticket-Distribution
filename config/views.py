"""Project-level views that do not belong to a specific application."""

from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import TemplateView

from apps.accounts.models import User
from apps.clients.models import Client
from apps.employees.models import Employee


class HomeView(LoginRequiredMixin, TemplateView):
    """Temporary dashboard until the dedicated dashboard app appears."""

    template_name = "home.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["employees_count"] = Employee.objects.count()
        context["clients_count"] = Client.objects.count()
        context["users_count"] = User.objects.count()
        return context
