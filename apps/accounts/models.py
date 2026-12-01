from django.contrib.auth.models import AbstractUser
from django.contrib.auth.models import UserManager as DjangoUserManager
from django.db import models


class UserManager(DjangoUserManager):
    """Ensure superusers created via CLI get the administrator role."""

    def create_superuser(self, username, email=None, password=None, **extra_fields):
        extra_fields.setdefault("role", self.model.Role.ADMIN)
        return super().create_superuser(username, email, password, **extra_fields)


class User(AbstractUser):
    """Custom user with a fixed role.

    Roles are a model field instead of Django groups: exactly three roles are
    defined by the domain, and a field keeps permission checks explicit.
    """

    class Role(models.TextChoices):
        ADMIN = "ADMIN", "Администратор"
        MANAGER = "MANAGER", "Менеджер"
        OPERATOR = "OPERATOR", "Оператор"

    role = models.CharField(
        "Роль",
        max_length=20,
        choices=Role.choices,
        default=Role.OPERATOR,
    )
    email = models.EmailField("Email", unique=True)
    phone = models.CharField("Телефон", max_length=20, blank=True)

    objects = UserManager()

    class Meta:
        verbose_name = "Пользователь"
        verbose_name_plural = "Пользователи"
        ordering = ["username"]

    def __str__(self) -> str:
        return self.get_full_name() or self.username

    def has_role(self, *roles: str) -> bool:
        """Return True if the user has any of the given roles."""
        return self.role in roles

    @property
    def is_admin_role(self) -> bool:
        return self.role == self.Role.ADMIN

    @property
    def is_manager_role(self) -> bool:
        return self.role == self.Role.MANAGER

    @property
    def is_operator_role(self) -> bool:
        return self.role == self.Role.OPERATOR
