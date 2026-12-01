from django.db.models import Q, QuerySet

from apps.clients.models import Client


def client_list(search: str = "") -> QuerySet[Client]:
    """Clients with their authors, optionally filtered by name or contacts."""
    queryset = Client.objects.select_related("created_by").order_by("name")
    if search:
        queryset = queryset.filter(
            Q(name__icontains=search) | Q(email__icontains=search) | Q(phone__icontains=search)
        )
    return queryset
