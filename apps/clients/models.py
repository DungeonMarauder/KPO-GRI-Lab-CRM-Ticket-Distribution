from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from apps.common.models import TimeStampedModel


class Client(TimeStampedModel):
    """Person or company that submits requests."""

    class Kind(models.TextChoices):
        INDIVIDUAL = "INDIVIDUAL", "Физическое лицо"
        COMPANY = "COMPANY", "Компания"

    kind = models.CharField(
        "Тип",
        max_length=20,
        choices=Kind.choices,
        default=Kind.INDIVIDUAL,
    )
    name = models.CharField("Наименование", max_length=255)
    email = models.EmailField("Email", blank=True)
    phone = models.CharField("Телефон", max_length=20, blank=True)
    address = models.CharField("Адрес", max_length=255, blank=True)
    notes = models.TextField("Комментарий", blank=True)
    is_active = models.BooleanField("Активен", default=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_clients",
        verbose_name="Создал",
    )

    class Meta:
        verbose_name = "Клиент"
        verbose_name_plural = "Клиенты"
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name

    def clean(self) -> None:
        super().clean()
        if not self.phone and not self.email:
            raise ValidationError("Укажите телефон или email клиента.")
