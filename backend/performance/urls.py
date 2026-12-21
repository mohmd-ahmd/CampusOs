from django.urls import path

from .views import (
    MonthlyPerformanceIssueCreateAPIView,
    PerformanceSchemeCreateAPIView
)
urlpatterns = [
    path(
        "monthly-issues/",
        MonthlyPerformanceIssueCreateAPIView.as_view(),
        name="monthly-performance-issue-create"
    ),
    path(
        "schemes/",
        PerformanceSchemeCreateAPIView.as_view(),
        name="performance-scheme-create"
    ),
]
