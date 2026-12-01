import pytest
from django.core.exceptions import ValidationError
from django.urls import reverse

from apps.employees.models import Employee


def test_anonymous_is_redirected_to_login(client):
    response = client.get(reverse("employees:list"))

    assert response.status_code == 302
    assert reverse("accounts:login") in response.url


def test_operator_cannot_view_employees(client, operator_user):
    client.force_login(operator_user)

    response = client.get(reverse("employees:list"))

    assert response.status_code == 403


def test_manager_sees_employee_list(client, manager_user, employee):
    client.force_login(manager_user)

    response = client.get(reverse("employees:list"))

    assert response.status_code == 200
    assert employee.user.username in response.content.decode()


def test_manager_cannot_create_employee(client, manager_user, operator_user):
    client.force_login(manager_user)

    response = client.get(reverse("employees:create"))

    assert response.status_code == 403


def test_admin_creates_employee(client, admin_user, operator_user):
    client.force_login(admin_user)

    response = client.post(
        reverse("employees:create"),
        {
            "user": operator_user.pk,
            "position": "Старший оператор",
            "status": Employee.Status.ACTIVE,
            "can_receive_tickets": "on",
            "hired_at": "2024-01-15",
        },
    )

    assert response.status_code == 302
    employee = Employee.objects.get(user=operator_user)
    assert employee.position == "Старший оператор"
    assert employee.is_available


def test_employee_cannot_be_linked_to_admin(admin_user):
    employee = Employee(user=admin_user, position="Администратор")

    with pytest.raises(ValidationError) as exc_info:
        employee.full_clean()

    assert "user" in exc_info.value.message_dict


def test_employee_unavailable_when_on_leave(employee):
    employee.status = Employee.Status.ON_LEAVE

    assert not employee.is_available


def test_employee_search_by_position(client, manager_user, employee):
    client.force_login(manager_user)

    response = client.get(reverse("employees:list"), {"q": "первой линии"})

    assert response.status_code == 200
    assert employee.user.username in response.content.decode()


def test_employee_search_excludes_non_matching(client, manager_user, employee):
    client.force_login(manager_user)

    response = client.get(reverse("employees:list"), {"q": "бухгалтер"})

    assert response.status_code == 200
    assert employee.user.username not in response.content.decode()
