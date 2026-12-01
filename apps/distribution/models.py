from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.employees.models import Employee
from apps.tickets.models import Ticket


class TicketAssignment(models.Model):
    """Append-only history of ticket assignments.

    Exactly one row per ticket may have ``released_at`` set to NULL; this is
    enforced by a partial unique index in PostgreSQL.
    """

    class Method(models.TextChoices):
        AUTO = "AUTO", "Автоматически"
        MANUAL = "MANUAL", "Вручную"

    class ReleaseReason(models.TextChoices):
        REASSIGNED = "REASSIGNED", "Переназначена"
        CLOSED = "CLOSED", "Заявка закрыта"
        CANCELLED = "CANCELLED", "Заявка отменена"

    ticket = models.ForeignKey(
        Ticket,
        on_delete=models.CASCADE,
        related_name="assignments",
        verbose_name="Заявка",
    )
    employee = models.ForeignKey(
        Employee,
        on_delete=models.PROTECT,
        related_name="assignments",
        verbose_name="Сотрудник",
    )
    assigned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="made_assignments",
        verbose_name="Назначил",
        null=True,
        blank=True,
        help_text="Пусто — назначено автоматически.",
    )
    method = models.CharField(
        "Способ",
        max_length=10,
        choices=Method.choices,
        default=Method.AUTO,
    )
    assigned_at = models.DateTimeField("Назначено", default=timezone.now)
    released_at = models.DateTimeField("Снято", null=True, blank=True)
    release_reason = models.CharField(
        "Причина снятия",
        max_length=20,
        choices=ReleaseReason.choices,
        blank=True,
    )
    note = models.TextField("Комментарий", blank=True)

    class Meta:
        verbose_name = "Назначение заявки"
        verbose_name_plural = "История назначений"
        ordering = ["-assigned_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["ticket"],
                condition=models.Q(released_at__isnull=True),
                name="unique_active_assignment_per_ticket",
            ),
        ]
        indexes = [
            models.Index(fields=["employee", "assigned_at"]),
            models.Index(fields=["ticket", "assigned_at"]),
        ]

    def __str__(self) -> str:
        return f"{self.ticket.number} → {self.employee.user}"

    @property
    def is_active(self) -> bool:
        return self.released_at is None
