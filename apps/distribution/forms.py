from django import forms

from apps.common.forms import BootstrapFormMixin
from apps.employees.models import Employee


class ReassignForm(BootstrapFormMixin, forms.Form):
    employee = forms.ModelChoiceField(
        label="Сотрудник",
        queryset=Employee.objects.none(),
    )
    note = forms.CharField(
        label="Причина переназначения",
        required=False,
        widget=forms.Textarea(attrs={"rows": 2}),
    )

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.fields["employee"].queryset = (
            Employee.objects.filter(
                status=Employee.Status.ACTIVE,
                can_receive_tickets=True,
                user__is_active=True,
            )
            .select_related("user")
            .order_by("user__username")
        )
