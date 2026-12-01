from django.contrib.messages.views import SuccessMessageMixin
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from apps.accounts.models import User
from apps.common.mixins import RoleRequiredMixin
from apps.employees.forms import EmployeeForm
from apps.employees.models import Employee
from apps.employees.selectors import employee_list

MANAGER_ROLES = (User.Role.ADMIN, User.Role.MANAGER)


class EmployeeListView(RoleRequiredMixin, ListView):
    allowed_roles = MANAGER_ROLES
    template_name = "employees/list.html"
    context_object_name = "employees"
    paginate_by = 20

    def get_queryset(self):
        self.search = self.request.GET.get("q", "").strip()
        return employee_list(self.search)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["search"] = self.search
        return context


class EmployeeDetailView(RoleRequiredMixin, DetailView):
    allowed_roles = MANAGER_ROLES
    model = Employee
    template_name = "employees/detail.html"
    context_object_name = "employee"


class EmployeeCreateView(RoleRequiredMixin, SuccessMessageMixin, CreateView):
    allowed_roles = (User.Role.ADMIN,)
    model = Employee
    form_class = EmployeeForm
    template_name = "employees/form.html"
    success_url = reverse_lazy("employees:list")
    success_message = "Сотрудник добавлен."

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "Новый сотрудник"
        return context


class EmployeeUpdateView(RoleRequiredMixin, SuccessMessageMixin, UpdateView):
    allowed_roles = (User.Role.ADMIN,)
    model = Employee
    form_class = EmployeeForm
    template_name = "employees/form.html"
    success_url = reverse_lazy("employees:list")
    success_message = "Данные сотрудника обновлены."

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "Редактирование сотрудника"
        return context


class EmployeeDeleteView(RoleRequiredMixin, DeleteView):
    allowed_roles = (User.Role.ADMIN,)
    model = Employee
    template_name = "employees/confirm_delete.html"
    success_url = reverse_lazy("employees:list")

    def form_valid(self, form):
        from django.contrib import messages

        response = super().form_valid(form)
        messages.success(self.request, "Сотрудник удалён.")
        return response
