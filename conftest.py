import pytest

from apps.accounts.models import User
from apps.clients.models import Client
from apps.employees.models import Employee

PASSWORD = "strong-password-123"


@pytest.fixture
def admin_user(db):
    return User.objects.create_user(
        username="admin",
        email="admin@example.com",
        password=PASSWORD,
        role=User.Role.ADMIN,
        is_staff=True,
    )


@pytest.fixture
def manager_user(db):
    return User.objects.create_user(
        username="manager",
        email="manager@example.com",
        password=PASSWORD,
        role=User.Role.MANAGER,
    )


@pytest.fixture
def operator_user(db):
    return User.objects.create_user(
        username="operator",
        email="operator@example.com",
        password=PASSWORD,
    )


@pytest.fixture
def employee(operator_user):
    return Employee.objects.create(
        user=operator_user,
        position="Оператор первой линии",
    )


@pytest.fixture
def second_employee(db):
    user = User.objects.create_user(
        username="operator-2",
        email="operator-2@example.com",
        password=PASSWORD,
    )
    return Employee.objects.create(user=user, position="Оператор второй линии")


@pytest.fixture
def client_record(admin_user):
    return Client.objects.create(
        name="ООО «Ромашка»",
        kind=Client.Kind.COMPANY,
        phone="+7 900 000-00-00",
        created_by=admin_user,
    )
