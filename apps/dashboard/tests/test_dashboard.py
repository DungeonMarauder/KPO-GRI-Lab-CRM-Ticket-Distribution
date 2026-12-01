from datetime import timedelta

from django.urls import reverse
from django.utils import timezone

from apps.dashboard.selectors import (
    average_resolution_time,
    daily_created,
    format_duration,
    status_breakdown,
    ticket_metrics,
)
from apps.tickets.models import Ticket


def make_ticket(*, client, author, assignee=None, status=Ticket.Status.NEW, subject="Заявка"):
    return Ticket.objects.create(
        client=client,
        subject=subject,
        description="Описание",
        created_by=author,
        assignee=assignee,
        status=status,
    )


def test_anonymous_is_redirected_from_statistics(client):
    response = client.get(reverse("statistics"))

    assert response.status_code == 302
    assert reverse("accounts:login") in response.url


def test_operator_cannot_view_statistics(client, operator_user):
    client.force_login(operator_user)

    response = client.get(reverse("statistics"))

    assert response.status_code == 403


def test_manager_sees_statistics(client, manager_user, admin_user, client_record):
    make_ticket(client=client_record, author=admin_user, subject="Открытая")
    client.force_login(manager_user)

    response = client.get(reverse("statistics"))

    assert response.status_code == 200
    content = response.content.decode()
    assert "Среднее решение" in content
    assert "Нагрузка сотрудников" in content


def test_operator_home_shows_only_own_metrics(
    client, operator_user, employee, admin_user, client_record
):
    make_ticket(
        client=client_record,
        author=admin_user,
        assignee=employee,
        status=Ticket.Status.ASSIGNED,
        subject="Своя",
    )
    make_ticket(client=client_record, author=admin_user, subject="Чужая")
    client.force_login(operator_user)

    response = client.get(reverse("home"))

    assert response.status_code == 200
    assert response.context["metrics"]["total"] == 1
    assert "Статистика" not in response.content.decode()


def test_manager_home_shows_statistics_link(client, manager_user, admin_user, client_record):
    make_ticket(client=client_record, author=admin_user)
    client.force_login(manager_user)

    response = client.get(reverse("home"))

    assert response.status_code == 200
    assert "Статистика" in response.content.decode()


def test_ticket_metrics_counts_statuses(admin_user, client_record, employee):
    make_ticket(client=client_record, author=admin_user)
    make_ticket(
        client=client_record,
        author=admin_user,
        assignee=employee,
        status=Ticket.Status.ASSIGNED,
    )
    make_ticket(
        client=client_record,
        author=admin_user,
        assignee=employee,
        status=Ticket.Status.IN_PROGRESS,
    )

    metrics = ticket_metrics(Ticket.objects.all())

    assert metrics["total"] == 3
    assert metrics["new"] == 1
    assert metrics["open"] == 2


def test_status_breakdown_percentages(admin_user, client_record):
    make_ticket(client=client_record, author=admin_user)
    make_ticket(client=client_record, author=admin_user)

    rows = {row["value"]: row for row in status_breakdown(Ticket.objects.all())}

    assert rows[Ticket.Status.NEW]["count"] == 2
    assert rows[Ticket.Status.NEW]["percent"] == 100
    assert rows[Ticket.Status.CLOSED]["count"] == 0


def test_daily_created_returns_seven_days(client_record, admin_user):
    make_ticket(client=client_record, author=admin_user)

    rows = daily_created(Ticket.objects.all())

    assert len(rows) == 7
    assert rows[-1]["count"] == 1


def test_average_resolution_time(admin_user, client_record):
    ticket = make_ticket(client=client_record, author=admin_user)
    now = timezone.now()
    Ticket.objects.filter(pk=ticket.pk).update(
        status=Ticket.Status.CLOSED,
        created_at=now - timedelta(hours=2),
        closed_at=now,
    )

    average = average_resolution_time(Ticket.objects.all())

    assert average is not None
    assert 119 <= average.total_seconds() / 60 <= 121


def test_format_duration():
    assert format_duration(timedelta(hours=2, minutes=5)) == "2 ч 5 мин"
    assert format_duration(timedelta(minutes=18)) == "18 мин"
    assert format_duration(None) == "—"


def test_statistics_counts_all_tickets(
    client, manager_user, admin_user, client_record, second_employee
):
    make_ticket(
        client=client_record,
        author=admin_user,
        assignee=second_employee,
        status=Ticket.Status.ASSIGNED,
    )
    client.force_login(manager_user)

    response = client.get(reverse("statistics"))

    assert response.context["metrics"]["total"] == 1
    assert len(response.context["daily"]) == 7
