from django.urls import path

from apps.distribution import views

app_name = "distribution"

urlpatterns = [
    path("", views.DistributionQueueView.as_view(), name="queue"),
    path("history/", views.AssignmentHistoryView.as_view(), name="history"),
    path(
        "tickets/<int:pk>/auto-assign/",
        views.AutoAssignView.as_view(),
        name="auto_assign",
    ),
    path(
        "tickets/<int:pk>/reassign/",
        views.ReassignView.as_view(),
        name="reassign",
    ),
]
