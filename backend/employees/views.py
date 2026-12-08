from rest_framework.exceptions import PermissionDenied
from accounts.services.authorization import has_permission
from rest_framework import generics
from rest_framework import filters
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from .models import Employee, EmployeeTransferHistory
from django.db import transaction
from django.utils import timezone
from .serializers import EmployeeSerializer, EmployeeTransferHistorySerializer
from .services import get_accessible_employees
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser



class EmployeeListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = EmployeeSerializer
    permission_classes = [IsAuthenticated]

    filterset_fields = ['employee_status', 'gender', 'campus_department',]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter,filters.OrderingFilter,]
    search_fields = ['employee_id', 'full_name', 'father_name', 'phone', 'designation',]
    ordering_fields = ['full_name', 'employee_id', 'date_joined','created_at',]
    ordering = ['full_name',]
    http_method_names = ['get', 'post', 'head', 'options']
    def get_queryset(self):
        return get_accessible_employees(self.request.user)
    def perform_create(self, serializer):
        campus_department = serializer.validated_data['campus_department']
        campus = campus_department.campus
        allowed = has_permission(
            self.request.user,
            "employees.add",
            campus=campus
        )
        if not allowed:
            raise PermissionDenied(
                "You do not have permission to add employees at this campus."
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
        source_campus = source_department.campus

        destination_department = serializer.validated_data.get(
            'campus_department',
            source_department
        )

        destination_campus = destination_department.campus

        if not has_permission(
            self.request.user,
            "employees.edit",
            campus=source_campus
        ):
            raise PermissionDenied(
                "You do not have permission to edit this employee."
            )

        is_transfer = source_department.id != destination_department.id

        if is_transfer:
            if not has_permission(
                self.request.user,
                "employees.transfer",
                campus=source_campus
            ):
                raise PermissionDenied(
                    "You do not have permission to transfer employees."
                )

            if not has_permission(
                self.request.user,
                "employees.transfer",
                campus=destination_campus
            ):
                raise PermissionDenied(
                    "You do not have permission to transfer employees "
                    "to the destination campus."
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
        campus = instance.campus_department.campus

        allowed = has_permission(
            self.request.user,
            "employees.delete",
            campus=campus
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

        # Check whether the user can view this employee
        accessible_employee = get_accessible_employees(
            self.request.user,
            permission_code="employees.view"
        ).filter(id=employee_id).first()

        if accessible_employee is None:
            raise PermissionDenied(
                "You do not have permission to view this employee's history."
            )

        # Return this employee's transfer history
        return EmployeeTransferHistory.objects.filter(
            employee=accessible_employee
        ).select_related(
            'employee',
            'from_department',
            'to_department',
            'transferred_by'
        )
