"""State-changing operations for ticket distribution."""

from django.db import transaction
from django.db.models import Count, F, Q
from django.utils import timezone

from apps.distribution.models import TicketAssignment
from apps.employees.models import Employee
from apps.tickets.models import Ticket


class DistributionError(Exception):
    """Base error for distribution operations."""


class NoAvailableEmployeeError(DistributionError):
    """Raised when no employee can receive the ticket."""


class AlreadyAssignedError(DistributionError):
    """Raised when a ticket already has an assignee."""


class InvalidAssigneeError(DistributionError):
    """Raised when the selected employee cannot receive tickets."""


class InvalidTransitionError(DistributionError):
    """Raised when a ticket status transition is not allowed."""


def _lock_available_employee_ids() -> list[int]:
    """Lock every candidate row in a stable order to serialize assignments."""
    return list(
        Employee.objects.select_for_update()
        .filter(
            status=Employee.Status.ACTIVE,
            can_receive_tickets=True,
            user__is_active=True,
        )
        .order_by("id")
        .values_list("id", flat=True)
    )


def _choose_least_loaded(employee_ids: list[int]) -> Employee | None:
    if not employee_ids:
        return None

    candidates = (
        Employee.objects.filter(pk__in=employee_ids)
        .annotate(
            open_tickets=Count(
                "tickets",
                filter=Q(tickets__status__in=Ticket.OPEN_STATUSES),
            )
        )
        .filter(Q(max_open_tickets__isnull=True) | Q(open_tickets__lt=F("max_open_tickets")))
    )
    return candidates.order_by(
        "open_tickets",
        F("last_assigned_at").asc(nulls_first=True),
        "pk",
    ).first()


def assign_ticket(
    ticket: Ticket,
    *,
    actor=None,
    method: str = TicketAssignment.Method.AUTO,
) -> TicketAssignment:
    """Assign a new ticket to the least loaded available employee."""
    with transaction.atomic():
        ticket = Ticket.objects.select_for_update().get(pk=ticket.pk)
        if ticket.assignee_id or ticket.status != Ticket.Status.NEW:
            raise AlreadyAssignedError("Заявка уже назначена или не является новой.")

        employee = _choose_least_loaded(_lock_available_employee_ids())
        if employee is None:
            raise NoAvailableEmployeeError("Нет доступных сотрудников для назначения.")

        now = timezone.now()
        ticket.assignee = employee
        ticket.status = Ticket.Status.ASSIGNED
        ticket.save(update_fields=["assignee", "status", "updated_at"])

        assignment = TicketAssignment.objects.create(
            ticket=ticket,
            employee=employee,
            assigned_by=actor,
            method=method,
        )
        Employee.objects.filter(pk=employee.pk).update(last_assigned_at=now)

    return assignment


def reassign_ticket(
    ticket: Ticket,
    employee: Employee,
    *,
    actor,
    note: str = "",
) -> TicketAssignment:
    """Manually reassign a ticket and record the change in the history."""
    with transaction.atomic():
        ticket = Ticket.objects.select_for_update().get(pk=ticket.pk)
        if ticket.status in Ticket.CLOSED_STATUSES:
            raise DistributionError("Нельзя переназначить закрытую заявку.")

        # Re-read the employee so availability checks use current data.
        employee = Employee.objects.select_related("user").get(pk=employee.pk)
        if not employee.is_available:
            raise InvalidAssigneeError("Сотрудник недоступен для назначения.")

        now = timezone.now()
        TicketAssignment.objects.filter(
            ticket=ticket,
            released_at__isnull=True,
        ).update(
            released_at=now,
            release_reason=TicketAssignment.ReleaseReason.REASSIGNED,
        )

        assignment = TicketAssignment.objects.create(
            ticket=ticket,
            employee=employee,
            assigned_by=actor,
            method=TicketAssignment.Method.MANUAL,
            note=note,
        )

        if ticket.status == Ticket.Status.NEW:
            ticket.status = Ticket.Status.ASSIGNED
        ticket.assignee = employee
        ticket.save(update_fields=["assignee", "status", "updated_at"])
        Employee.objects.filter(pk=employee.pk).update(last_assigned_at=now)

    return assignment


def change_status(ticket: Ticket, new_status: str) -> Ticket:
    """Move a ticket to an allowed status and release the assignment if needed."""
    with transaction.atomic():
        ticket = Ticket.objects.select_for_update().get(pk=ticket.pk)
        allowed = Ticket.ALLOWED_TRANSITIONS.get(ticket.status, ())
        if new_status not in allowed:
            raise InvalidTransitionError(
                f"Переход из статуса «{ticket.get_status_display()}» "
                f"в «{Ticket.Status(new_status).label}» невозможен."
            )

        ticket.status = new_status
        if new_status in Ticket.CLOSED_STATUSES:
            ticket.closed_at = timezone.now()
        ticket.save(update_fields=["status", "closed_at", "updated_at"])

        if new_status in Ticket.CLOSED_STATUSES:
            TicketAssignment.objects.filter(
                ticket=ticket,
                released_at__isnull=True,
            ).update(
                released_at=timezone.now(),
                release_reason=TicketAssignment.ReleaseReason(new_status),
            )

    return ticket
