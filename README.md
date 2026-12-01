# CRM Request Distribution System

Веб-приложение для регистрации, автоматического распределения и обработки
клиентских заявок между сотрудниками организации. Учебный проект в рамках
лабораторной работы.

Главная особенность — автоматическое распределение заявок по алгоритму
**Least Loaded**: новая заявка уходит сотруднику с наименьшим количеством
незавершённых заявок. При равной нагрузке выбирается тот, кто дольше не получал
заявок.

## Технологии

| Слой | Технология |
| --- | --- |
| Язык | Python 3.12+ |
| Веб-фреймворк | Django 5.2 LTS |
| База данных | PostgreSQL 16 |
| Интерфейс | HTML, CSS, Bootstrap 5 |
| Контейнеризация | Docker, Docker Compose |
| Тестирование | pytest, pytest-django, factory_boy |
| Качество кода | Ruff |

## Роли

- **Администратор** — пользователи, сотрудники, клиенты, заявки, статистика.
- **Менеджер** — сотрудники, клиенты, заявки, ручное переназначение, статистика.
- **Оператор** — работа с назначенными ему заявками.

## Текущий статус

Этап 1 — **каркас проекта**:

- [x] настройки Django с разделением по окружениям;
- [x] PostgreSQL через переменные окружения;
- [x] Dockerfile и Docker Compose (`web` + `db`);
- [x] кастомная модель пользователя с ролями;
- [x] вход и выход, защищённая главная панель;
- [x] базовый адаптивный шаблон Bootstrap.

Этап 2 — **справочники и права**:

- [x] управление пользователями (создание, роли, блокировка);
- [x] справочник сотрудников: профиль, статус, доступность, лимит заявок;
- [x] справочник клиентов с поиском и валидацией контактов;
- [x] проверка ролей на сервере (`RoleRequiredMixin`);
- [x] пагинация, поиск, сообщения об операциях;
- [x] тесты моделей, форм, прав доступа и CRUD.

Бизнес-модули (заявки, распределение, история, статистика) появятся на
следующих этапах.

## Запуск

```bash
cp .env.example .env
docker compose up --build
```

Приложение: <http://localhost:8000>.

Создать администратора:

```bash
docker compose exec web python manage.py createsuperuser
```

Админка Django: <http://localhost:8000/admin/>.

## Тесты

```bash
docker compose run --rm web pytest
```

## Структура

```
.
├── apps/
│   ├── common/            # TimeStampedModel, RoleRequiredMixin, формы
│   ├── accounts/          # Пользователь, роли, вход/выход, пользователи
│   ├── employees/         # Сотрудники и их доступность
│   └── clients/           # Клиенты
├── config/
│   ├── settings/          # base, dev, test, prod
│   ├── urls.py
│   ├── views.py
│   └── wsgi.py / asgi.py
├── docker/
│   ├── Dockerfile
│   └── entrypoint.sh
├── static/css/app.css
├── templates/
│   ├── base.html
│   ├── home.html
│   ├── partials/          # форма, пагинация
│   ├── accounts/          # вход, пользователи
│   ├── employees/
│   └── clients/
├── conftest.py            # общие фикстуры pytest
├── docker-compose.yml
├── pyproject.toml
└── .env.example
```

Соглашения разработки — в [AGENTS.md](AGENTS.md), правила Django-кода — в
[.opencode/skills/django-developer/SKILL.md](.opencode/skills/django-developer/SKILL.md).
