from django.contrib import messages
from django.contrib.messages.views import SuccessMessageMixin
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from apps.accounts.models import User
from apps.clients.forms import ClientForm
from apps.clients.models import Client
from apps.clients.selectors import client_list
from apps.common.mixins import RoleRequiredMixin

CLIENT_ROLES = (User.Role.ADMIN, User.Role.MANAGER)


class ClientListView(RoleRequiredMixin, ListView):
    allowed_roles = CLIENT_ROLES
    template_name = "clients/list.html"
    context_object_name = "clients"
    paginate_by = 20

    def get_queryset(self):
        self.search = self.request.GET.get("q", "").strip()
        return client_list(self.search)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["search"] = self.search
        return context


class ClientDetailView(RoleRequiredMixin, DetailView):
    allowed_roles = CLIENT_ROLES
    model = Client
    template_name = "clients/detail.html"
    context_object_name = "client"


class ClientCreateView(RoleRequiredMixin, SuccessMessageMixin, CreateView):
    allowed_roles = CLIENT_ROLES
    model = Client
    form_class = ClientForm
    template_name = "clients/form.html"
    success_url = reverse_lazy("clients:list")
    success_message = "Клиент добавлен."

    def form_valid(self, form):
        form.instance.created_by = self.request.user
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "Новый клиент"
        return context


class ClientUpdateView(RoleRequiredMixin, SuccessMessageMixin, UpdateView):
    allowed_roles = CLIENT_ROLES
    model = Client
    form_class = ClientForm
    template_name = "clients/form.html"
    success_url = reverse_lazy("clients:list")
    success_message = "Данные клиента обновлены."

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "Редактирование клиента"
        return context


class ClientDeleteView(RoleRequiredMixin, DeleteView):
    allowed_roles = CLIENT_ROLES
    model = Client
    template_name = "clients/confirm_delete.html"
    success_url = reverse_lazy("clients:list")

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, "Клиент удалён.")
        return response
