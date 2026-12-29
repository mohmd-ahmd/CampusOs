from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status

from django.shortcuts import get_object_or_404

from employees.models import Employee
from accounts.services.authorization import has_permission

from .models import EmployeePerformance
from .annual_reports import calculate_annual_performance


class EmployeePerformanceHistoryAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request, employee_id):

        employee = get_object_or_404(
            Employee,
            id=employee_id,
        )

        if not has_permission(
            request.user,
            "performance.view",
            campus_department=employee.campus_department,
        ):
            return Response(
                {"error": "Permission denied."},
                status=status.HTTP_403_FORBIDDEN,
            )

        academic_years = EmployeePerformance.objects.filter(
            employee=employee,
            status=EmployeePerformance.Status.APPROVED,
        ).values_list(
            "issue__scheme__academic_year",
            flat=True,
        ).distinct().order_by(
            "issue__scheme__academic_year"
        )

        history = []

        for year in academic_years:

            report = calculate_annual_performance(
                employee,
                year,
            )

            if report["total_maximum"] == 0:
                continue

            history.append({
                "academic_year": year,
                "total_obtained": report["total_obtained"],
                "total_maximum": report["total_maximum"],
                "percentage": report["percentage"],
            })

        return Response({
            "employee_id": employee.employee_id,
            "full_name": employee.full_name,
            "performance_history": history,
        })