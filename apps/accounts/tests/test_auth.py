from django.urls import reverse

from apps.accounts.models import User


def test_operator_defaults_to_operator_role(operator_user):
    assert operator_user.role == User.Role.OPERATOR
    assert operator_user.is_operator_role
    assert not operator_user.is_admin_role


def test_user_string_representation_prefers_full_name(operator_user):
    operator_user.first_name = "Иван"
    operator_user.last_name = "Петров"
    assert str(operator_user) == "Иван Петров"
    assert str(User(username="no-name", email="x@example.com")) == "no-name"


def test_create_superuser_gets_admin_role(db):
    user = User.objects.create_superuser(
        username="root",
        email="root@example.com",
        password="strong-password-123",
    )

    assert user.role == User.Role.ADMIN
    assert user.is_superuser


def test_home_requires_authentication(client):
    response = client.get(reverse("home"))

    assert response.status_code == 302
    assert reverse("accounts:login") in response.url


def test_home_renders_for_authenticated_user(client, operator_user):
    client.force_login(operator_user)

    response = client.get(reverse("home"))

    assert response.status_code == 200
    assert "Панель управления" in response.content.decode()


def test_login_page_renders(client):
    response = client.get(reverse("accounts:login"))

    assert response.status_code == 200
    assert "Вход в систему" in response.content.decode()


def test_operator_can_log_in(client, operator_user):
    response = client.post(
        reverse("accounts:login"),
        {"username": operator_user.username, "password": "strong-password-123"},
    )

    assert response.status_code == 302
    assert response.url == reverse("home")


def test_wrong_password_is_rejected(client, operator_user):
    response = client.post(
        reverse("accounts:login"),
        {"username": operator_user.username, "password": "wrong-password"},
    )

    assert response.status_code == 200
    assert response.context["form"].errors
