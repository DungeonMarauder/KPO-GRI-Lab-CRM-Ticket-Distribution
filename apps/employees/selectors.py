from django.db.models import Q, QuerySet

from apps.employees.models import Employee


def employee_list(search: str = "") -> QuerySet[Employee]:
    """Employees with their user accounts, optionally filtered by a query."""
    queryset = Employee.objects.select_related("user").order_by("user__username")
    if search:
        queryset = queryset.filter(
            Q(user__username__icontains=search)
            | Q(user__first_name__icontains=search)
            | Q(user__last_name__icontains=search)
            | Q(position__icontains=search)
        )
    return queryset
