from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied


class RoleRequiredMixin(LoginRequiredMixin):
    """Restrict a class-based view to a set of roles.

    Authentication is required. An authenticated user without the required
    role receives 403 instead of a redirect, so the check is always enforced
    on the server regardless of what the interface shows.
    """

    allowed_roles: tuple[str, ...] = ()

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated and not self._has_allowed_role(request.user):
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)

    def _has_allowed_role(self, user) -> bool:
        return user.is_superuser or user.role in self.allowed_roles
