import uuid

from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.common.models import TimeStampedModel
from apps.employees.models import Employee


class Ticket(TimeStampedModel):
    """A client request that is assigned to an employee."""

    class Status(models.TextChoices):
        NEW = "NEW", "Новая"
        ASSIGNED = "ASSIGNED", "Назначена"
        IN_PROGRESS = "IN_PROGRESS", "В работе"
        RESOLVED = "RESOLVED", "Решена"
        CLOSED = "CLOSED", "Закрыта"
        CANCELLED = "CANCELLED", "Отменена"

    class Priority(models.TextChoices):
        LOW = "LOW", "Низкий"
        NORMAL = "NORMAL", "Обычный"
        HIGH = "HIGH", "Высокий"
        CRITICAL = "CRITICAL", "Критический"

    class Source(models.TextChoices):
        WEB = "WEB", "Сайт"
        PHONE = "PHONE", "Телефон"
        EMAIL = "EMAIL", "Email"
        OTHER = "OTHER", "Другое"

    OPEN_STATUSES = (Status.ASSIGNED, Status.IN_PROGRESS)
    CLOSED_STATUSES = (Status.CLOSED, Status.CANCELLED)
    ALLOWED_TRANSITIONS = {
        Status.NEW: (Status.CANCELLED,),
        Status.ASSIGNED: (Status.IN_PROGRESS, Status.RESOLVED, Status.CANCELLED),
        Status.IN_PROGRESS: (Status.RESOLVED, Status.CANCELLED),
        Status.RESOLVED: (Status.CLOSED, Status.CANCELLED),
        Status.CLOSED: (),
        Status.CANCELLED: (),
    }

    number = models.CharField("Номер", max_length=20, unique=True, editable=False)
    subject = models.CharField("Тема", max_length=255)
    description = models.TextField("Описание")
    client = models.ForeignKey(
        "clients.Client",
        on_delete=models.PROTECT,
        related_name="tickets",
        verbose_name="Клиент",
    )
    assignee = models.ForeignKey(
        Employee,
        on_delete=models.PROTECT,
        related_name="tickets",
        verbose_name="Исполнитель",
        null=True,
        blank=True,
    )
    status = models.CharField(
        "Статус",
        max_length=20,
        choices=Status.choices,
        default=Status.NEW,
        db_index=True,
    )
    priority = models.CharField(
        "Приоритет",
        max_length=20,
        choices=Priority.choices,
        default=Priority.NORMAL,
    )
    source = models.CharField(
        "Источник",
        max_length=20,
        choices=Source.choices,
        default=Source.WEB,
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_tickets",
        verbose_name="Создал",
    )
    due_at = models.DateTimeField("Срок", null=True, blank=True)
    closed_at = models.DateTimeField("Закрыта", null=True, blank=True)

    class Meta:
        verbose_name = "Заявка"
        verbose_name_plural = "Заявки"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status", "priority"]),
            models.Index(fields=["assignee", "status"]),
            models.Index(fields=["created_at"]),
        ]
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(closed_at__isnull=True) & ~models.Q(status__in=("CLOSED", "CANCELLED"))
                )
                | (
                    models.Q(closed_at__isnull=False) & models.Q(status__in=("CLOSED", "CANCELLED"))
                ),
                name="ticket_closed_at_matches_status",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.number} — {self.subject}"

    def save(self, *args, **kwargs):
        if self.number:
            return super().save(*args, **kwargs)

        # The number depends on the primary key, so persist a temporary unique
        # value first and replace it right after the row exists.
        self.number = f"TMP-{uuid.uuid4().hex[:12]}"
        super().save(*args, **kwargs)
        self.number = f"REQ-{timezone.localdate(self.created_at):%Y}-{self.pk:06d}"
        return super().save(update_fields=["number"])

    @property
    def is_open(self) -> bool:
        return self.status in self.OPEN_STATUSES

    @property
    def is_closed(self) -> bool:
        return self.status in self.CLOSED_STATUSES

    @property
    def priority_badge(self) -> str:
        return {
            self.Priority.LOW: "secondary",
            self.Priority.NORMAL: "info",
            self.Priority.HIGH: "warning",
            self.Priority.CRITICAL: "danger",
        }[self.priority]

    @property
    def status_badge(self) -> str:
        return {
            self.Status.NEW: "secondary",
            self.Status.ASSIGNED: "primary",
            self.Status.IN_PROGRESS: "info",
            self.Status.RESOLVED: "success",
            self.Status.CLOSED: "dark",
            self.Status.CANCELLED: "danger",
        }[self.status]
