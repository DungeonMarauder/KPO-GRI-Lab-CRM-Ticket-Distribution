from django import forms
from django.db.models import Q
from django.utils import timezone

from apps.clients.models import Client
from apps.common.forms import BootstrapFormMixin
from apps.tickets.models import Ticket


class TicketForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Ticket
        fields = (
            "client",
            "subject",
            "description",
            "priority",
            "source",
            "due_at",
        )
        widgets = {
            "description": forms.Textarea(attrs={"rows": 4}),
            "due_at": forms.DateTimeInput(
                attrs={"type": "datetime-local"},
                format="%Y-%m-%dT%H:%M",
            ),
        }

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        clients = Client.objects.filter(is_active=True)
        if self.instance.pk:
            clients = Client.objects.filter(Q(is_active=True) | Q(pk=self.instance.client_id))
        self.fields["client"].queryset = clients.order_by("name")
        self.fields["due_at"].input_formats = ["%Y-%m-%dT%H:%M"]

    def clean(self):
        cleaned_data = super().clean()
        due_at = cleaned_data.get("due_at")
        if due_at and due_at < timezone.now():
            self.add_error("due_at", "Срок не может быть в прошлом.")
        return cleaned_data


class StatusChangeForm(forms.Form):
    status = forms.ChoiceField(label="Новый статус", choices=())

    def __init__(self, ticket: Ticket, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        allowed = Ticket.ALLOWED_TRANSITIONS.get(ticket.status, ())
        self.fields["status"].choices = [
            (status, Ticket.Status(status).label) for status in allowed
        ]
        self.fields["status"].widget.attrs.update({"class": "form-select"})
