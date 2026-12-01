from rest_framework import generics
from rest_framework import filters
from django_filters.rest_framework import DjangoFilterBackend
from .models import Employee
from .serializers import EmployeeSerializer


class EmployeeListCreateAPIView(generics.ListCreateAPIView):
    queryset = Employee.objects.all()
    serializer_class = EmployeeSerializer

    filterset_fields = ['employee_status', 'gender', 'campus_department',]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter,filters.OrderingFilter,]
    search_fields = ['employee_id', 'full_name', 'father_name', 'phone', 'designation',]
    ordering_fields = ['full_name', 'employee_id', 'date_joined','created_at',]
    ordering = ['full_name',]
class EmployeeDetailAPIView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Employee.objects.all()
    serializer_class = EmployeeSerializer
