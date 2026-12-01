from django import forms

from apps.clients.models import Client
from apps.common.forms import BootstrapFormMixin


class ClientForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Client
        fields = (
            "kind",
            "name",
            "email",
            "phone",
            "address",
            "notes",
            "is_active",
        )
        widgets = {
            "notes": forms.Textarea(attrs={"rows": 3}),
        }
