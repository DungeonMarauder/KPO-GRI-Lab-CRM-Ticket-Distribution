"""Project-level views that do not belong to a specific application."""

from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import TemplateView


class HomeView(LoginRequiredMixin, TemplateView):
    """Temporary dashboard placeholder until the dashboard app appears."""

    template_name = "home.html"
