
from rest_framework import mixins, viewsets
from rest_framework.permissions import BasePermission
from rest_framework.permissions import IsAuthenticated
from accounts.services.authorization import has_permission

from .models import (
    Organization,
    Trustee,
    Zone,
    ZoneHead,
    Campus,
)

from departments.models import CampusDepartment

from .serializers import (
    OrganizationSerializer,
    TrusteeSerializer,
    ZoneSerializer,
    ZoneHeadSerializer,
    CampusSerializer,
)


class IsMainHR(BasePermission):

    def has_permission(self, request, view):
        user = request.user

        return bool(
            user
            and user.is_authenticated
            and user.is_active
            and user.is_main_hr
        )


class SafeModelViewSet(
    mixins.CreateModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    mixins.ListModelMixin,
    viewsets.GenericViewSet
):
    pass


class ScopedOrganizationViewSet(SafeModelViewSet):

    permission_classes = [IsAuthenticated]
    def check_permissions(self, request):

        super().check_permissions(request)

        if not request.user.is_active:
            self.permission_denied(request)

        if self.action not in ["list", "retrieve"]:
            if not request.user.is_main_hr:
                self.permission_denied(request)
    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user

        if user.is_main_hr:
            return queryset

        if self.action not in ["list", "retrieve"]:
            return queryset.none()

        return self.get_scoped_queryset(queryset, user)

    def get_scoped_queryset(self, queryset, user):
        return queryset.none()


class OrganizationViewSet(ScopedOrganizationViewSet):

    queryset = Organization.objects.all()
    serializer_class = OrganizationSerializer

    def get_scoped_queryset(self, queryset, user):

        allowed_ids = []

        for organization in queryset:

            if has_permission(
                user,
                "organizations.view",
                organization=organization
            ):
                allowed_ids.append(organization.pk)

        return queryset.filter(pk__in=allowed_ids)


class ZoneViewSet(ScopedOrganizationViewSet):

    queryset = Zone.objects.select_related("organization")
    serializer_class = ZoneSerializer

    def get_scoped_queryset(self, queryset, user):

        allowed_ids = []

        for zone in queryset:

            if has_permission(
                user,
                "organizations.view",
                zone=zone
            ):
                allowed_ids.append(zone.pk)

        return queryset.filter(pk__in=allowed_ids)


class CampusViewSet(ScopedOrganizationViewSet):

    queryset = Campus.objects.select_related(
        "zone",
        "zone__organization"
    )

    serializer_class = CampusSerializer

    def get_scoped_queryset(self, queryset, user):

        allowed_ids = []

        for campus in queryset:

            if has_permission(
                user,
                "organizations.view",
                campus=campus
            ):
                allowed_ids.append(campus.pk)

            else:
                departments = CampusDepartment.objects.filter(
                    campus=campus
                )

                for department in departments:

                    if has_permission(
                        user,
                        "organizations.view",
                        campus_department=department
                    ):
                        allowed_ids.append(campus.pk)
                        break

        return queryset.filter(pk__in=allowed_ids)


class TrusteeViewSet(SafeModelViewSet):

    queryset = Trustee.objects.all()
    serializer_class = TrusteeSerializer
    permission_classes = [IsMainHR]


class ZoneHeadViewSet(SafeModelViewSet):

    queryset = ZoneHead.objects.select_related("zone")
    serializer_class = ZoneHeadSerializer
    permission_classes = [IsMainHR]