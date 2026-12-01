from django.urls import reverse

from apps.clients.models import Client


def test_anonymous_is_redirected_to_login(client):
    response = client.get(reverse("clients:list"))

    assert response.status_code == 302
    assert reverse("accounts:login") in response.url


def test_operator_cannot_view_clients(client, operator_user):
    client.force_login(operator_user)

    response = client.get(reverse("clients:list"))

    assert response.status_code == 403


def test_manager_sees_clients(client, manager_user, client_record):
    client.force_login(manager_user)

    response = client.get(reverse("clients:list"))

    assert response.status_code == 200
    assert client_record.name in response.content.decode()


def test_manager_creates_client_with_author(client, manager_user):
    client.force_login(manager_user)

    response = client.post(
        reverse("clients:create"),
        {
            "kind": Client.Kind.INDIVIDUAL,
            "name": "Иванов Иван",
            "email": "",
            "phone": "+7 900 222-33-44",
            "address": "",
            "notes": "",
        },
    )

    assert response.status_code == 302
    created = Client.objects.get(name="Иванов Иван")
    assert created.created_by == manager_user


def test_client_requires_contact(client, manager_user):
    client.force_login(manager_user)

    response = client.post(
        reverse("clients:create"),
        {
            "kind": Client.Kind.INDIVIDUAL,
            "name": "Без контактов",
            "email": "",
            "phone": "",
            "address": "",
            "notes": "",
        },
    )

    assert response.status_code == 200
    assert not Client.objects.filter(name="Без контактов").exists()
    assert "Укажите телефон или email клиента." in response.content.decode()


def test_client_search_by_phone(client, manager_user, client_record):
    client.force_login(manager_user)

    response = client.get(reverse("clients:list"), {"q": "000-00-00"})

    assert response.status_code == 200
    assert client_record.name in response.content.decode()


def test_client_detail_is_available_to_manager(client, manager_user, client_record):
    client.force_login(manager_user)

    response = client.get(reverse("clients:detail", args=[client_record.pk]))

    assert response.status_code == 200
    assert client_record.name in response.content.decode()
