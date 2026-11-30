from rest_framework import generics,filters
from .models import Department
from. serializers import DepartmentSerializer
from .pagination import DepartmentPagination

class DepartmentListCreateAPIView(generics.ListCreateAPIView):
    queryset = Department.objects.all()

    serializer_class = DepartmentSerializer
    pagination_class = DepartmentPagination
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    ordering_fields = ['name', 'code', 'created_at']
    ordering = ['name']
    search_fields = ['name', 'code']
    def get_queryset(self):
        queryset = super().get_queryset()

        is_active = self.request.query_params.get('is_active')

        if is_active =='true':
            queryset = queryset.filter(is_active=True)
        elif is_active =='false':
            queryset = queryset.filter(is_active=False)
        return queryset
    

class DepartmentDetailAPIView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Department.objects.all()
    serializer_class = DepartmentSerializer

# Create your views here.
