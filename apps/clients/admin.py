from django.contrib import admin

from apps.clients.models import Client


@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    list_display = ("name", "kind", "phone", "email", "is_active", "created_at")
    list_filter = ("kind", "is_active")
    search_fields = ("name", "phone", "email")
    readonly_fields = ("created_at", "updated_at")
