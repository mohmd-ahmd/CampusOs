from rest_framework import viewsets
from rest_framework.permissions import BasePermission

from django.contrib.auth import get_user_model
from django.shortcuts import get_object_or_404
from .serializers import UserSerializer

from .models import (
    Permission,
    UserAccessAssignment,
    UserAccessAssignmentPermissions,
)

from .serializers import (
    PermissionSerializer,
    UserAccessAssignmentSerializer,
    UserAccessAssignmentPermissionsSerializer,
    AdminResetPasswordSerializer,
    ChangePasswordSerializer
)
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status

from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError
User = get_user_model()




class IsMainHR(BasePermission):
    def has_permission(self, request, view):
        user = request.user

        return bool(
            user
            and user.is_authenticated
            and user.is_active
            and user.is_main_hr
        )


class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsMainHR]

    http_method_names = [
        "get",
        "post",
        "put",
        "patch",
        "head",
        "options",
    ]
class PermissionViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Permission.objects.all()

    serializer_class = PermissionSerializer

    permission_classes = [IsMainHR]
class UserAccessAssignmentViewSet(
    viewsets.ModelViewSet
):
    queryset = UserAccessAssignment.objects.select_related(
        "user",
        "organization",
        "zone",
        "campus",
        "campus_department",
        "created_by",
    )
    http_method_names = [
    "get",
    "post",
    "put",
    "patch",
    "head",
    "options",
    ]

    serializer_class = UserAccessAssignmentSerializer

    permission_classes = [IsMainHR]

    def perform_create(self, serializer):
        serializer.save(
            created_by=self.request.user
        )
class UserAccessAssignmentPermissionsViewSet(
    viewsets.ModelViewSet
):
    queryset = (
        UserAccessAssignmentPermissions.objects
        .select_related(
            "assignment",
            "permission",
        )
    )

    serializer_class = (
        UserAccessAssignmentPermissionsSerializer
    )

    permission_classes = [IsMainHR]
class ChangePasswordAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(
            data=request.data,
            context={"request": request},
        )

        serializer.is_valid(raise_exception=True)

        user = request.user

        user.set_password(
            serializer.validated_data["new_password"]
        )

        user.save(update_fields=["password"])

        return Response(
            {"message": "Password changed successfully."},
            status=status.HTTP_200_OK,
        )
class LogoutAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        refresh_token = request.data.get("refresh")

        if not refresh_token:
            return Response(
                {"error": "Refresh token is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            token = RefreshToken(refresh_token)

            if str(token["user_id"]) != str(request.user.pk):
                return Response(
                    {"error": "Invalid token owner."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            token.blacklist()

            return Response(
                {"message": "Logged out successfully."},
                status=status.HTTP_200_OK,
            )

        except TokenError:
            return Response(
                {"error": "Invalid or expired refresh token."},
                status=status.HTTP_400_BAD_REQUEST,
            )
class AdminResetPasswordAPIView(APIView):
    permission_classes = [IsMainHR]

    def post(self, request, pk):
        User = get_user_model()

        user = get_object_or_404(User, pk=pk)

        if user.is_main_hr:
            return Response(
                {"detail": "Use change password for Main HR."},
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = AdminResetPasswordSerializer(
            instance=user,
            data=request.data
        )

        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(
            {"detail": "Password reset successfully."},
            status=status.HTTP_200_OK
        )