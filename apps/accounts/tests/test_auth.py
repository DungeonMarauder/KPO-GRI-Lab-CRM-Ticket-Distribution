import pytest
from django.urls import reverse

from apps.accounts.models import User


@pytest.fixture
def operator(db):
    return User.objects.create_user(
        username="operator",
        email="operator@example.com",
        password="strong-password-123",
    )


def test_user_defaults_to_operator_role(operator):
    assert operator.role == User.Role.OPERATOR
    assert operator.is_operator_role
    assert not operator.is_admin_role


def test_user_string_representation_prefers_full_name(operator):
    operator.first_name = "Иван"
    operator.last_name = "Петров"
    assert str(operator) == "Иван Петров"
    assert str(User(username="no-name", email="x@example.com")) == "no-name"


def test_home_requires_authentication(client):
    response = client.get(reverse("home"))

    assert response.status_code == 302
    assert reverse("accounts:login") in response.url


def test_login_page_renders(client):
    response = client.get(reverse("accounts:login"))

    assert response.status_code == 200
    assert "Вход в систему" in response.content.decode()


def test_operator_can_log_in(client, operator):
    response = client.post(
        reverse("accounts:login"),
        {"username": operator.username, "password": "strong-password-123"},
    )

    assert response.status_code == 302
    assert response.url == reverse("home")


def test_wrong_password_is_rejected(client, operator):
    response = client.post(
        reverse("accounts:login"),
        {"username": operator.username, "password": "wrong-password"},
    )

    assert response.status_code == 200
    assert response.context["form"].errors
