
from rest_framework.exceptions import PermissionDenied
from accounts.services.authorization import has_permission
from rest_framework import generics
from rest_framework import filters
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from django.db import transaction
from django.utils import timezone
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser

from .models import Employee, EmployeeTransferHistory
from .serializers import EmployeeSerializer, EmployeeTransferHistorySerializer
from .services import get_accessible_employees


class EmployeeListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = EmployeeSerializer
    permission_classes = [IsAuthenticated]

    filterset_fields = ['employee_status', 'gender', 'campus_department']
    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    search_fields = [
        'employee_id', 'full_name', 'father_name', 'phone', 'designation'
    ]
    ordering_fields = [
        'full_name', 'employee_id', 'date_joined', 'created_at'
    ]
    ordering = ['full_name']
    http_method_names = ['get', 'post', 'head', 'options']

    def get_queryset(self):
        return get_accessible_employees(self.request.user)

    def perform_create(self, serializer):
        campus_department = serializer.validated_data['campus_department']

        allowed = has_permission(
            self.request.user,
            "employees.add",
            campus_department=campus_department
        )

        if not allowed:
            raise PermissionDenied(
                "You do not have permission to add employees "
                "in this department."
            )

        serializer.save()

    parser_classes = [
        MultiPartParser,
        FormParser,
        JSONParser,
    ]


class EmployeeDetailAPIView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = EmployeeSerializer
    permission_classes = [IsAuthenticated]

    http_method_names = [
        'get', 'put', 'patch', 'delete', 'head', 'options'
    ]

    def get_queryset(self):
        if self.request.method in ['PUT', 'PATCH']:
            permission_code = "employees.edit"
        elif self.request.method == 'DELETE':
            permission_code = "employees.delete"
        else:
            permission_code = "employees.view"

        return get_accessible_employees(
            self.request.user,
            permission_code=permission_code
        )

    def perform_update(self, serializer):
        employee = serializer.instance

        source_department = employee.campus_department

        destination_department = serializer.validated_data.get(
            'campus_department',
            source_department
        )

        # Check permission to edit in the source department.
        if not has_permission(
            self.request.user,
            "employees.edit",
            campus_department=source_department
        ):
            raise PermissionDenied(
                "You do not have permission to edit this employee."
            )

        is_transfer = source_department.id != destination_department.id

        if is_transfer:
            # Check transfer permission in the source department.
            if not has_permission(
                self.request.user,
                "employees.transfer",
                campus_department=source_department
            ):
                raise PermissionDenied(
                    "You do not have permission to transfer employees "
                    "from this department."
                )

            # Check transfer permission in the destination department.
            if not has_permission(
                self.request.user,
                "employees.transfer",
                campus_department=destination_department
            ):
                raise PermissionDenied(
                    "You do not have permission to transfer employees "
                    "to this department."
                )

        with transaction.atomic():
            updated_employee = serializer.save()

            if is_transfer:
                EmployeeTransferHistory.objects.create(
                    employee=updated_employee,
                    from_department=source_department,
                    to_department=destination_department,
                    transfer_date=timezone.localdate(),
                    transferred_by=self.request.user,
                )

    def perform_destroy(self, instance):
        department = instance.campus_department

        allowed = has_permission(
            self.request.user,
            "employees.delete",
            campus_department=department
        )

        if not allowed:
            raise PermissionDenied(
                "You do not have permission to delete this employee."
            )

        instance.delete()

    parser_classes = [
        MultiPartParser,
        FormParser,
        JSONParser,
    ]


class EmployeeTransferHistoryAPIView(generics.ListAPIView):
    serializer_class = EmployeeTransferHistorySerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        employee_id = self.kwargs['pk']

        accessible_employee = get_accessible_employees(
            self.request.user,
            permission_code="employees.view"
        ).filter(id=employee_id).first()

        if accessible_employee is None:
            raise PermissionDenied(
                "You do not have permission to view this employee's history."
            )

        return EmployeeTransferHistory.objects.filter(
            employee=accessible_employee
        ).select_related(
            'employee',
            'from_department',
            'to_department',
            'transferred_by'
        )
