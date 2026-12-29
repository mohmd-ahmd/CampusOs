from rest_framework.routers import DefaultRouter

from .views import (
    UserViewSet,
    PermissionViewSet,
    UserAccessAssignmentViewSet,
    UserAccessAssignmentPermissionsViewSet,
    ChangePasswordAPIView,
    LogoutAPIView,
    AdminResetPasswordAPIView
)
from .views import (
    UserViewSet,
    PermissionViewSet,
    UserAccessAssignmentViewSet,
    UserAccessAssignmentPermissionsViewSet,
    ChangePasswordAPIView,
    LogoutAPIView
)
from django.urls import path

router = DefaultRouter()

router.register(
    "users",
    UserViewSet,
    basename="account-user",
)

router.register(
    "permissions",
    PermissionViewSet,
    basename="account-permission",
)

router.register(
    "assignments",
    UserAccessAssignmentViewSet,
    basename="access-assignment",
)

router.register(
    "assignment-permissions",
    UserAccessAssignmentPermissionsViewSet,
    basename="assignment-permission",
)

urlpatterns = [
    path(
        "change-password/",
        ChangePasswordAPIView.as_view(),
        name="change-password",
    ),
    path(
    "logout/",
    LogoutAPIView.as_view(),
    name="logout",
    ),
    path(
    "users/<int:pk>/reset-password/",
    AdminResetPasswordAPIView.as_view(),
    name="admin-reset-password"
    ),
]

urlpatterns += router.urls