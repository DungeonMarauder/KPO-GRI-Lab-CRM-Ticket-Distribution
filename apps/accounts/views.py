from django.contrib.messages.views import SuccessMessageMixin
from django.urls import reverse_lazy
from django.views.generic import CreateView, ListView, UpdateView

from apps.accounts.forms import UserCreateForm, UserUpdateForm
from apps.accounts.models import User
from apps.common.mixins import RoleRequiredMixin


class UserListView(RoleRequiredMixin, ListView):
    allowed_roles = (User.Role.ADMIN,)
    model = User
    template_name = "accounts/user_list.html"
    context_object_name = "users"
    paginate_by = 20

    def get_queryset(self):
        return User.objects.order_by("username")


class UserCreateView(RoleRequiredMixin, SuccessMessageMixin, CreateView):
    allowed_roles = (User.Role.ADMIN,)
    model = User
    form_class = UserCreateForm
    template_name = "accounts/user_form.html"
    success_url = reverse_lazy("accounts:user_list")
    success_message = "Пользователь создан."

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "Новый пользователь"
        return context


class UserUpdateView(RoleRequiredMixin, SuccessMessageMixin, UpdateView):
    allowed_roles = (User.Role.ADMIN,)
    model = User
    form_class = UserUpdateForm
    template_name = "accounts/user_form.html"
    success_url = reverse_lazy("accounts:user_list")
    success_message = "Пользователь обновлён."

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "Редактирование пользователя"
        return context
