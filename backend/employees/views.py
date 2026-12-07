from rest_framework.exceptions import PermissionDenied
from accounts.services.authorization import has_permission
from rest_framework import generics
from rest_framework import filters
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from .models import Employee
from .serializers import EmployeeSerializer
from .services import get_accessible_employees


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
class EmployeeDetailAPIView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Employee.objects.all()
    serializer_class = EmployeeSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ['get','put','patch', 'head', 'options']

    def get_queryset(self):
        if self.request.method in ['PUT', 'PATCH']:
            permission_code = "employees.edit"
        else:
            permission_code = "employees.view"
        return get_accessible_employees(self.request.user,
            permission_code=permission_code
            )
    def perform_update(self, serializer):
        employee = serializer.instance
        campus = employee.campus_department.campus

        allowed = has_permission(
            self.request.user,
            "employees.edit",
            campus=campus
        )
        if not allowed:
            raise PermissionDenied(
                "You do not have permssion to edit this employee."
            )
        serializer.save()

