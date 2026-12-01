from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.views import View
from django.views.generic import CreateView, DetailView, ListView, UpdateView

from apps.accounts.models import User
from apps.common.mixins import RoleRequiredMixin
from apps.distribution.services import DistributionError, assign_ticket, change_status
from apps.tickets.forms import StatusChangeForm, TicketForm
from apps.tickets.models import Ticket
from apps.tickets.selectors import ticket_list, ticket_queryset_for


class TicketListView(LoginRequiredMixin, ListView):
    template_name = "tickets/list.html"
    context_object_name = "tickets"
    paginate_by = 20

    def get_queryset(self):
        self.search = self.request.GET.get("q", "").strip()
        self.status = self.request.GET.get("status", "").strip()
        self.priority = self.request.GET.get("priority", "").strip()
        return ticket_list(
            self.request.user,
            search=self.search,
            status=self.status,
            priority=self.priority,
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(
            {
                "search": self.search,
                "selected_status": self.status,
                "selected_priority": self.priority,
                "statuses": Ticket.Status.choices,
                "priorities": Ticket.Priority.choices,
            }
        )
        return context


class TicketDetailView(LoginRequiredMixin, DetailView):
    template_name = "tickets/detail.html"
    context_object_name = "ticket"

    def get_queryset(self):
        return ticket_queryset_for(self.request.user).prefetch_related(
            "assignments__employee__user",
            "assignments__assigned_by",
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["status_form"] = StatusChangeForm(self.object)
        context["can_reassign"] = self.request.user.is_superuser or self.request.user.role in (
            User.Role.ADMIN,
            User.Role.MANAGER,
        )
        return context


class TicketCreateView(LoginRequiredMixin, CreateView):
    model = Ticket
    form_class = TicketForm
    template_name = "tickets/form.html"

    def form_valid(self, form):
        form.instance.created_by = self.request.user
        response = super().form_valid(form)
        try:
            assignment = assign_ticket(self.object, actor=None)
        except DistributionError as exc:
            messages.warning(self.request, f"Заявка создана, но не распределена: {exc}")
        else:
            self.object.refresh_from_db()
            messages.success(
                self.request,
                f"Заявка назначена сотруднику {assignment.employee.user}.",
            )
        return response

    def get_success_url(self):
        return reverse("tickets:detail", args=[self.object.pk])

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "Новая заявка"
        return context


class TicketUpdateView(RoleRequiredMixin, UpdateView):
    allowed_roles = (User.Role.ADMIN, User.Role.MANAGER)
    model = Ticket
    form_class = TicketForm
    template_name = "tickets/form.html"

    def get_queryset(self):
        return ticket_queryset_for(self.request.user)

    def get_success_url(self):
        return reverse("tickets:detail", args=[self.object.pk])

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "Редактирование заявки"
        return context


class TicketStatusUpdateView(LoginRequiredMixin, View):
    """POST-only status transition, validated by the domain service."""

    def post(self, request, pk):
        ticket = get_object_or_404(ticket_queryset_for(request.user), pk=pk)
        form = StatusChangeForm(ticket, data=request.POST)
        if not form.is_valid():
            messages.error(request, "Выбран недопустимый статус.")
            return redirect("tickets:detail", pk=ticket.pk)

        try:
            change_status(ticket, form.cleaned_data["status"])
        except DistributionError as exc:
            messages.error(request, str(exc))
        else:
            messages.success(request, "Статус заявки обновлён.")
        return redirect("tickets:detail", pk=ticket.pk)
