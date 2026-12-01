from django import forms
from django.db.models import Q

from apps.accounts.models import User
from apps.common.forms import BootstrapFormMixin
from apps.employees.models import Employee


class EmployeeForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Employee
        fields = (
            "user",
            "position",
            "status",
            "can_receive_tickets",
            "max_open_tickets",
            "hired_at",
        )

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        queryset = User.objects.filter(
            role__in=(User.Role.OPERATOR, User.Role.MANAGER),
        )
        if self.instance.pk:
            queryset = queryset.filter(Q(employee__isnull=True) | Q(pk=self.instance.user_id))
        else:
            queryset = queryset.filter(employee__isnull=True)
        self.fields["user"].queryset = queryset.order_by("username")
        self.fields["user"].help_text = "Пользователь без профиля сотрудника."
