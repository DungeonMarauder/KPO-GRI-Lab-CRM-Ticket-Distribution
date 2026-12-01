from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from apps.accounts.models import User
from apps.common.models import TimeStampedModel


class Employee(TimeStampedModel):
    """Work profile of an employee who can receive client requests."""

    class Status(models.TextChoices):
        ACTIVE = "ACTIVE", "Работает"
        ON_LEAVE = "ON_LEAVE", "В отпуске"
        SICK = "SICK", "На больничном"
        INACTIVE = "INACTIVE", "Неактивен"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="employee",
        verbose_name="Пользователь",
    )
    position = models.CharField("Должность", max_length=100)
    status = models.CharField(
        "Статус",
        max_length=20,
        choices=Status.choices,
        default=Status.ACTIVE,
    )
    can_receive_tickets = models.BooleanField("Получает заявки", default=True)
    max_open_tickets = models.PositiveSmallIntegerField(
        "Максимум открытых заявок",
        null=True,
        blank=True,
        help_text="Пусто — без ограничения.",
    )
    last_assigned_at = models.DateTimeField(
        "Последнее назначение",
        null=True,
        blank=True,
        help_text="Используется для выбора при равной нагрузке.",
    )
    hired_at = models.DateField("Дата приёма", default=timezone.localdate)

    class Meta:
        verbose_name = "Сотрудник"
        verbose_name_plural = "Сотрудники"
        ordering = ["user__username"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(max_open_tickets__isnull=True)
                | models.Q(max_open_tickets__gt=0),
                name="employee_max_open_tickets_positive",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.user} ({self.position})"

    def clean(self) -> None:
        super().clean()
        if self.user_id and self.user.role not in (User.Role.OPERATOR, User.Role.MANAGER):
            raise ValidationError({"user": "Сотрудником может быть только оператор или менеджер."})

    @property
    def is_available(self) -> bool:
        """Whether the employee can receive new requests right now."""
        return (
            self.status == self.Status.ACTIVE and self.can_receive_tickets and self.user.is_active
        )
