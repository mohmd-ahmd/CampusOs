import re
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status
from django.shortcuts import get_object_or_404
from employees.models import Employee
from accounts.services.authorization import has_permission
from .annual_reports import calculate_annual_performance

class AnnualPerformanceReportAPIView(APIView):
    permission_classes= [IsAuthenticated]
    def get(self, request, employee_id):
        employee = get_object_or_404(
            Employee, 
            id=employee_id
        )
        if not has_permission(
            request.user,
            "performance.view",
            campus_department=employee.campus_department
        ):
            return Response(
                {"detail" : "Permission denied"},
                status=status.HTTP_403_FORBIDDEN
            )
        academic_year = request.query_params.get(
            "academic_year"
        )
        if not academic_year or not re.fullmatch(
            r"\d{4}-\d{4}", academic_year
        ):
            return Response(
                {"detail": "Enter a valid academic Year. "},
                status=status.HTTP_400_BAD_REQUEST
            )
        start, end = map(int, academic_year.split("-"))
        if end != start  + 1:
            return Response(
                {"detail": "Invalid academic Year. "}
            )
        report = calculate_annual_performance(
            employee, 
            academic_year
        )
        return Response({
            "employee_id": employee.employee_id,
            "full_name": employee.full_name,
            **report
        })