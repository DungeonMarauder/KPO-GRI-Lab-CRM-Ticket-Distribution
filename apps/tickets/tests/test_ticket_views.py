import pytest
from django.urls import reverse

from apps.accounts.models import User
from apps.distribution.models import TicketAssignment
from apps.distribution.services import assign_ticket, reassign_ticket
from apps.employees.models import Employee
from apps.tickets.models import Ticket


@pytest.fixture
def second_employee(db):
    user = User.objects.create_user(
        username="operator-2",
        email="operator-2@example.com",
        password="strong-password-123",
    )
    return Employee.objects.create(user=user, position="Оператор")


def make_ticket(*, client, author, assignee=None, status=Ticket.Status.NEW, subject="Заявка"):
    return Ticket.objects.create(
        client=client,
        subject=subject,
        description="Описание",
        created_by=author,
        assignee=assignee,
        status=status,
    )


def test_anonymous_cannot_view_tickets(client):
    response = client.get(reverse("tickets:list"))

    assert response.status_code == 302
    assert reverse("accounts:login") in response.url


def test_operator_sees_only_own_tickets(client, operator_user, employee, admin_user, client_record):
    own = make_ticket(
        client=client_record,
        author=admin_user,
        assignee=employee,
        status=Ticket.Status.ASSIGNED,
        subject="Своя заявка",
    )
    foreign = make_ticket(
        client=client_record,
        author=admin_user,
        status=Ticket.Status.NEW,
        subject="Чужая заявка",
    )
    client.force_login(operator_user)

    response = client.get(reverse("tickets:list"))
    content = response.content.decode()

    assert response.status_code == 200
    assert own.subject in content
    assert foreign.subject not in content


def test_operator_gets_404_for_foreign_ticket(client, operator_user, admin_user, client_record):
    foreign = make_ticket(client=client_record, author=admin_user)
    client.force_login(operator_user)

    response = client.get(reverse("tickets:detail", args=[foreign.pk]))

    assert response.status_code == 404


def test_operator_cannot_access_distribution_queue(client, operator_user):
    client.force_login(operator_user)

    response = client.get(reverse("distribution:queue"))

    assert response.status_code == 403


def test_manager_can_access_distribution_queue(client, manager_user):
    client.force_login(manager_user)

    response = client.get(reverse("distribution:queue"))

    assert response.status_code == 200


def test_operator_creates_ticket_and_it_is_assigned(client, operator_user, employee, client_record):
    client.force_login(operator_user)

    response = client.post(
        reverse("tickets:create"),
        {
            "client": client_record.pk,
            "subject": "Не работает сайт",
            "description": "Ошибка 500 на главной",
            "priority": Ticket.Priority.HIGH,
            "source": Ticket.Source.WEB,
            "due_at": "",
        },
    )

    assert response.status_code == 302
    ticket = Ticket.objects.get(subject="Не работает сайт")
    assert ticket.status == Ticket.Status.ASSIGNED
    assert ticket.assignee == employee
    assert ticket.created_by == operator_user
    assert TicketAssignment.objects.filter(ticket=ticket).count() == 1


def test_ticket_stays_new_without_available_employees(client, manager_user, client_record):
    client.force_login(manager_user)

    response = client.post(
        reverse("tickets:create"),
        {
            "client": client_record.pk,
            "subject": "Без исполнителя",
            "description": "Нет сотрудников",
            "priority": Ticket.Priority.NORMAL,
            "source": Ticket.Source.PHONE,
            "due_at": "",
        },
        follow=True,
    )

    assert response.status_code == 200
    ticket = Ticket.objects.get(subject="Без исполнителя")
    assert ticket.status == Ticket.Status.NEW
    assert ticket.assignee is None
    assert "не распределена" in response.content.decode()


def test_operator_changes_status_of_own_ticket(
    client, operator_user, employee, admin_user, client_record
):
    ticket = make_ticket(
        client=client_record,
        author=admin_user,
        assignee=employee,
        status=Ticket.Status.ASSIGNED,
    )
    client.force_login(operator_user)

    response = client.post(
        reverse("tickets:status", args=[ticket.pk]),
        {"status": Ticket.Status.IN_PROGRESS},
    )

    assert response.status_code == 302
    ticket.refresh_from_db()
    assert ticket.status == Ticket.Status.IN_PROGRESS


def test_operator_cannot_change_foreign_ticket_status(
    client, operator_user, admin_user, client_record, second_employee
):
    ticket = make_ticket(
        client=client_record,
        author=admin_user,
        assignee=second_employee,
        status=Ticket.Status.ASSIGNED,
    )
    client.force_login(operator_user)

    response = client.post(
        reverse("tickets:status", args=[ticket.pk]),
        {"status": Ticket.Status.IN_PROGRESS},
    )

    assert response.status_code == 404


def test_operator_cannot_reassign(client, operator_user, employee, admin_user, client_record):
    ticket = make_ticket(client=client_record, author=admin_user, assignee=employee)
    client.force_login(operator_user)

    response = client.get(reverse("distribution:reassign", args=[ticket.pk]))

    assert response.status_code == 403


def test_manager_reassigns_ticket(
    client, manager_user, employee, second_employee, admin_user, client_record
):
    ticket = make_ticket(client=client_record, author=admin_user)
    assign_ticket(ticket)
    client.force_login(manager_user)

    response = client.post(
        reverse("distribution:reassign", args=[ticket.pk]),
        {"employee": second_employee.pk, "note": "Перегрузка"},
    )

    assert response.status_code == 302
    ticket.refresh_from_db()
    assert ticket.assignee == second_employee
    assert TicketAssignment.objects.filter(ticket=ticket, released_at__isnull=True).count() == 1


def test_manager_cannot_reassign_closed_ticket(
    client, manager_user, employee, admin_user, client_record
):
    ticket = make_ticket(
        client=client_record,
        author=admin_user,
        assignee=employee,
        status=Ticket.Status.NEW,
    )
    Ticket.objects.filter(pk=ticket.pk).update(
        status=Ticket.Status.CLOSED,
        closed_at="2026-01-01T10:00:00Z",
    )
    ticket.refresh_from_db()
    client.force_login(manager_user)

    response = client.post(
        reverse("distribution:reassign", args=[ticket.pk]),
        {"employee": employee.pk, "note": ""},
    )

    assert response.status_code == 200
    assert "закрытую" in response.content.decode()


def test_history_is_visible_to_manager(client, manager_user, employee, admin_user, client_record):
    ticket = make_ticket(client=client_record, author=admin_user)
    assign_ticket(ticket)
    client.force_login(manager_user)

    response = client.get(reverse("distribution:history"))

    assert response.status_code == 200
    assert ticket.number in response.content.decode()


def test_operator_sees_only_own_history(
    client, operator_user, employee, second_employee, admin_user, client_record
):
    own_ticket = make_ticket(client=client_record, author=admin_user)
    reassign_ticket(own_ticket, employee, actor=admin_user)
    foreign_ticket = make_ticket(client=client_record, author=admin_user)
    reassign_ticket(foreign_ticket, second_employee, actor=admin_user)

    client.force_login(operator_user)
    response = client.get(reverse("distribution:history"))
    content = response.content.decode()

    assert response.status_code == 200
    assert own_ticket.number in content
    assert foreign_ticket.number not in content
