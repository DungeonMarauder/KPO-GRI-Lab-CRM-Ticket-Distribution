from django.urls import reverse

from apps.accounts.models import User


def test_anonymous_is_redirected_to_login(client):
    response = client.get(reverse("accounts:user_list"))

    assert response.status_code == 302
    assert reverse("accounts:login") in response.url


def test_operator_cannot_manage_users(client, operator_user):
    client.force_login(operator_user)

    response = client.get(reverse("accounts:user_list"))

    assert response.status_code == 403


def test_manager_cannot_manage_users(client, manager_user):
    client.force_login(manager_user)

    response = client.get(reverse("accounts:user_list"))

    assert response.status_code == 403


def test_admin_sees_user_list(client, admin_user, operator_user):
    client.force_login(admin_user)

    response = client.get(reverse("accounts:user_list"))

    assert response.status_code == 200
    assert operator_user.username in response.content.decode()


def test_admin_creates_user(client, admin_user):
    client.force_login(admin_user)

    response = client.post(
        reverse("accounts:user_create"),
        {
            "username": "new-manager",
            "first_name": "Новый",
            "last_name": "Менеджер",
            "email": "new-manager@example.com",
            "phone": "+7 900 111-22-33",
            "role": User.Role.MANAGER,
            "password1": "another-strong-password-1",
            "password2": "another-strong-password-1",
        },
    )

    assert response.status_code == 302
    created = User.objects.get(username="new-manager")
    assert created.role == User.Role.MANAGER
    assert created.check_password("another-strong-password-1")


def test_admin_can_deactivate_user(client, admin_user, operator_user):
    client.force_login(admin_user)

    response = client.post(
        reverse("accounts:user_update", args=[operator_user.pk]),
        {
            "username": operator_user.username,
            "first_name": "",
            "last_name": "",
            "email": operator_user.email,
            "phone": "",
            "role": User.Role.OPERATOR,
        },
    )

    assert response.status_code == 302
    operator_user.refresh_from_db()
    assert operator_user.is_active is False
