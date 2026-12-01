from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404, redirect
from django.views import View
from django.views.generic import FormView, ListView

from apps.accounts.models import User
from apps.common.mixins import RoleRequiredMixin
from apps.distribution.forms import ReassignForm
from apps.distribution.models import TicketAssignment
from apps.distribution.selectors import assignment_history, employee_workload
from apps.distribution.services import (
    DistributionError,
    assign_ticket,
    reassign_ticket,
)
from apps.employees.models import Employee
from apps.tickets.models import Ticket
from apps.tickets.selectors import unassigned_tickets

MANAGER_ROLES = (User.Role.ADMIN, User.Role.MANAGER)


class DistributionQueueView(RoleRequiredMixin, ListView):
    allowed_roles = MANAGER_ROLES
    template_name = "distribution/queue.html"
    context_object_name = "tickets"
    paginate_by = 20

    def get_queryset(self):
        return unassigned_tickets()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["workload"] = employee_workload()
        context["unassigned_count"] = self.object_list.count()
        return context


class AutoAssignView(RoleRequiredMixin, View):
    allowed_roles = MANAGER_ROLES

    def post(self, request, pk):
        ticket = get_object_or_404(Ticket, pk=pk)
        try:
            assignment = assign_ticket(ticket, actor=request.user)
        except DistributionError as exc:
            messages.error(request, str(exc))
        else:
            messages.success(
                request,
                f"Заявка {ticket.number} назначена сотруднику {assignment.employee.user}.",
            )
        return redirect("tickets:detail", pk=ticket.pk)


class ReassignView(RoleRequiredMixin, FormView):
    allowed_roles = MANAGER_ROLES
    template_name = "distribution/reassign.html"
    form_class = ReassignForm

    def dispatch(self, request, *args, **kwargs):
        self.ticket = get_object_or_404(
            Ticket.objects.select_related("client", "assignee__user"),
            pk=kwargs["pk"],
        )
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["ticket"] = self.ticket
        return context

    def form_valid(self, form):
        try:
            reassign_ticket(
                self.ticket,
                form.cleaned_data["employee"],
                actor=self.request.user,
                note=form.cleaned_data.get("note", ""),
            )
        except DistributionError as exc:
            form.add_error(None, str(exc))
            return self.form_invalid(form)

        messages.success(self.request, "Заявка переназначена.")
        return redirect("tickets:detail", pk=self.ticket.pk)


class AssignmentHistoryView(LoginRequiredMixin, ListView):
    template_name = "distribution/history.html"
    context_object_name = "assignments"
    paginate_by = 30

    def get_queryset(self):
        employee_id = self.request.GET.get("employee", "")
        self.employee_id = int(employee_id) if employee_id.isdigit() else None
        self.method = self.request.GET.get("method", "").strip()
        return assignment_history(
            self.request.user,
            employee_id=self.employee_id,
            method=self.method,
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        employees = Employee.objects.select_related("user")
        if not (user.is_superuser or user.role in MANAGER_ROLES):
            employees = employees.filter(user=user)
        context.update(
            {
                "employees": employees.order_by("user__username"),
                "methods": TicketAssignment.Method.choices,
                "selected_employee": self.employee_id,
                "selected_method": self.method,
            }
        )
        return context
