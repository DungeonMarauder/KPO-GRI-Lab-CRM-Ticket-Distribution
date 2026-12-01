from datetime import timedelta

import pytest
from django.utils import timezone

from apps.accounts.models import User
from apps.distribution.models import TicketAssignment
from apps.distribution.services import (
    AlreadyAssignedError,
    InvalidAssigneeError,
    InvalidTransitionError,
    NoAvailableEmployeeError,
    assign_ticket,
    change_status,
    reassign_ticket,
)
from apps.employees.models import Employee
from apps.tickets.models import Ticket


def make_employee(username: str, **kwargs) -> Employee:
    user = User.objects.create_user(
        username=username,
        email=f"{username}@example.com",
        password="strong-password-123",
    )
    return Employee.objects.create(user=user, position="Оператор", **kwargs)


def make_ticket(
    *,
    client,
    author,
    assignee=None,
    status=Ticket.Status.NEW,
    subject="Тестовая заявка",
) -> Ticket:
    return Ticket.objects.create(
        client=client,
        subject=subject,
        description="Описание заявки",
        created_by=author,
        assignee=assignee,
        status=status,
    )


@pytest.fixture
def employees(db):
    return [make_employee(f"operator-{index}") for index in range(1, 4)]


def test_ticket_number_is_generated(client_record, admin_user):
    ticket = make_ticket(client=client_record, author=admin_user)

    assert ticket.number == f"REQ-{timezone.localdate():%Y}-{ticket.pk:06d}"


def test_assigns_to_least_loaded_employee(employees, client_record, admin_user):
    first, second, third = employees
    for _ in range(2):
        make_ticket(
            client=client_record,
            author=admin_user,
            assignee=first,
            status=Ticket.Status.IN_PROGRESS,
        )
    make_ticket(
        client=client_record,
        author=admin_user,
        assignee=second,
        status=Ticket.Status.ASSIGNED,
    )

    ticket = make_ticket(client=client_record, author=admin_user)
    assignment = assign_ticket(ticket)

    ticket.refresh_from_db()
    assert ticket.assignee == third
    assert ticket.status == Ticket.Status.ASSIGNED
    assert assignment.employee == third
    assert assignment.method == TicketAssignment.Method.AUTO
    assert assignment.assigned_by is None


def test_minimum_load_counts_only_open_tickets(employees, client_record, admin_user):
    first, second, third = employees
    # A resolved ticket must not count as load.
    make_ticket(
        client=client_record,
        author=admin_user,
        assignee=first,
        status=Ticket.Status.RESOLVED,
    )
    make_ticket(
        client=client_record,
        author=admin_user,
        assignee=second,
        status=Ticket.Status.IN_PROGRESS,
    )

    ticket = make_ticket(client=client_record, author=admin_user)
    assign_ticket(ticket)

    ticket.refresh_from_db()
    # first has zero open tickets (the resolved one does not count) and wins
    # the tie against third by primary key; were the resolved ticket counted,
    # third would be chosen instead.
    assert ticket.assignee == first


def test_employee_never_assigned_wins_tie(employees, client_record, admin_user):
    first, second, third = employees
    now = timezone.now()
    Employee.objects.filter(pk=first.pk).update(last_assigned_at=now - timedelta(days=2))
    Employee.objects.filter(pk=second.pk).update(last_assigned_at=now - timedelta(days=1))

    ticket = make_ticket(client=client_record, author=admin_user)
    assign_ticket(ticket)

    ticket.refresh_from_db()
    assert ticket.assignee == third


def test_oldest_last_assignment_wins_tie(employees, client_record, admin_user):
    first, second, third = employees
    now = timezone.now()
    Employee.objects.filter(pk=first.pk).update(last_assigned_at=now - timedelta(days=2))
    Employee.objects.filter(pk=second.pk).update(last_assigned_at=now - timedelta(days=1))
    Employee.objects.filter(pk=third.pk).update(last_assigned_at=now - timedelta(days=3))

    ticket = make_ticket(client=client_record, author=admin_user)
    assign_ticket(ticket)

    ticket.refresh_from_db()
    assert ticket.assignee == third


@pytest.mark.parametrize(
    "employee_kwargs",
    [
        {"status": Employee.Status.ON_LEAVE},
        {"status": Employee.Status.SICK},
        {"can_receive_tickets": False},
    ],
)
def test_unavailable_employees_are_excluded(employee_kwargs, employees, client_record, admin_user):
    for employee in employees:
        Employee.objects.filter(pk=employee.pk).update(**employee_kwargs)

    ticket = make_ticket(client=client_record, author=admin_user)

    with pytest.raises(NoAvailableEmployeeError):
        assign_ticket(ticket)

    ticket.refresh_from_db()
    assert ticket.assignee is None
    assert ticket.status == Ticket.Status.NEW
    assert not TicketAssignment.objects.filter(ticket=ticket).exists()


def test_inactive_user_is_excluded(employees, client_record, admin_user):
    for employee in employees:
        employee.user.is_active = False
        employee.user.save(update_fields=["is_active"])

    ticket = make_ticket(client=client_record, author=admin_user)

    with pytest.raises(NoAvailableEmployeeError):
        assign_ticket(ticket)


def test_employee_at_max_load_is_excluded(employees, client_record, admin_user):
    first, second, third = employees
    Employee.objects.filter(pk__in=[first.pk, third.pk]).update(can_receive_tickets=False)
    Employee.objects.filter(pk=second.pk).update(max_open_tickets=1)
    make_ticket(
        client=client_record,
        author=admin_user,
        assignee=second,
        status=Ticket.Status.ASSIGNED,
    )

    ticket = make_ticket(client=client_record, author=admin_user)

    with pytest.raises(NoAvailableEmployeeError):
        assign_ticket(ticket)


def test_second_assign_raises(employees, client_record, admin_user):
    ticket = make_ticket(client=client_record, author=admin_user)
    assign_ticket(ticket)
    ticket.refresh_from_db()

    with pytest.raises(AlreadyAssignedError):
        assign_ticket(ticket)


def test_assignment_updates_last_assigned_at(employees, client_record, admin_user):
    ticket = make_ticket(client=client_record, author=admin_user)
    assignment = assign_ticket(ticket)

    employee = Employee.objects.get(pk=assignment.employee_id)
    assert employee.last_assigned_at is not None
    assert TicketAssignment.objects.filter(ticket=ticket).count() == 1


def test_manual_reassign_closes_previous_assignment(
    employees, client_record, admin_user, manager_user
):
    first, second, _ = employees
    ticket = make_ticket(client=client_record, author=admin_user)
    assign_ticket(ticket)

    reassign_ticket(ticket, second, actor=manager_user, note="Заболел")

    ticket.refresh_from_db()
    assert ticket.assignee == second
    assert TicketAssignment.objects.filter(ticket=ticket, released_at__isnull=True).count() == 1

    previous = TicketAssignment.objects.get(
        ticket=ticket,
        employee=first,
        released_at__isnull=False,
    )
    assert previous.release_reason == TicketAssignment.ReleaseReason.REASSIGNED

    current = TicketAssignment.objects.get(ticket=ticket, released_at__isnull=True)
    assert current.employee == second
    assert current.method == TicketAssignment.Method.MANUAL
    assert current.assigned_by == manager_user
    assert current.note == "Заболел"


def test_manual_reassign_rejects_unavailable_employee(
    employees, client_record, admin_user, manager_user
):
    _, second, _ = employees
    Employee.objects.filter(pk=second.pk).update(status=Employee.Status.ON_LEAVE)
    ticket = make_ticket(client=client_record, author=admin_user)

    with pytest.raises(InvalidAssigneeError):
        reassign_ticket(ticket, second, actor=manager_user)

    ticket.refresh_from_db()
    assert ticket.assignee is None


def test_manual_reassign_assigns_new_ticket(employees, client_record, admin_user, manager_user):
    _, second, _ = employees
    ticket = make_ticket(client=client_record, author=admin_user)

    reassign_ticket(ticket, second, actor=manager_user)

    ticket.refresh_from_db()
    assert ticket.status == Ticket.Status.ASSIGNED
    assert ticket.assignee == second


def test_closing_ticket_releases_assignment(employees, client_record, admin_user):
    ticket = make_ticket(client=client_record, author=admin_user)
    assign_ticket(ticket)
    ticket.refresh_from_db()

    change_status(ticket, Ticket.Status.IN_PROGRESS)
    change_status(ticket, Ticket.Status.RESOLVED)
    change_status(ticket, Ticket.Status.CLOSED)

    ticket.refresh_from_db()
    assert ticket.status == Ticket.Status.CLOSED
    assert ticket.closed_at is not None

    assignment = TicketAssignment.objects.get(ticket=ticket)
    assert assignment.released_at is not None
    assert assignment.release_reason == TicketAssignment.ReleaseReason.CLOSED


def test_invalid_transition_is_rejected(employees, client_record, admin_user):
    ticket = make_ticket(client=client_record, author=admin_user)

    with pytest.raises(InvalidTransitionError):
        change_status(ticket, Ticket.Status.CLOSED)

    ticket.refresh_from_db()
    assert ticket.status == Ticket.Status.NEW
