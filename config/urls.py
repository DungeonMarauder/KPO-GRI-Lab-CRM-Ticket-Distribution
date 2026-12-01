"""Root URL configuration."""

from django.contrib import admin
from django.urls import include, path

from config.views import HomeView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("apps.accounts.urls")),
    path("employees/", include("apps.employees.urls")),
    path("clients/", include("apps.clients.urls")),
    path("tickets/", include("apps.tickets.urls")),
    path("distribution/", include("apps.distribution.urls")),
    path("", HomeView.as_view(), name="home"),
]
