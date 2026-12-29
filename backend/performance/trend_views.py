import re
from collections import defaultdict
from decimal import Decimal

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status

from employees.models import Employee
from accounts.services.authorization import has_permission
from .annual_reports import calculate_annual_performance


class MonthlyPerformanceTrendAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        academic_year = request.query_params.get("academic_year")

        if not academic_year or not re.fullmatch(
            r"\d{4}-\d{4}", academic_year
        ):
            return Response(
                {"error": "Valid academic year is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        start_year, end_year = map(int, academic_year.split("-"))

        if end_year != start_year + 1:
            return Response(
                {"error": "Invalid academic year range."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        employees = Employee.objects.select_related(
            "campus_department"
        )

        campus_id = request.query_params.get("campus_id")
        department_id = request.query_params.get("department_id")
        if campus_id:
            employees = employees.filter(
                campus_department__campus_id=campus_id
            )
            if department_id:
                employees = employees.filter(
                    campus_department__department_id=department_id
                )

        if campus_id:
            employees = employees.filter(
                campus_department__campus_id=campus_id
            )

        months = defaultdict(list)

        for employee in employees:
            if not has_permission(
                request.user,
                "performance.view",
                campus_department=employee.campus_department,
            ):
                continue

            report = calculate_annual_performance(
                employee, academic_year
            )

            for result in report["monthly_breakdown"]:
                months[result["month"]].append(
                    result["percentage"]
                )

        trend = []

        for month, percentages in sorted(months.items()):
            average = sum(percentages, Decimal("0.00")) / len(percentages)

            trend.append({
                "month": month,
                "total_employees": len(percentages),
                "average_percentage": round(average, 2),
            })

        return Response({
            "academic_year": academic_year,
            "monthly_trend": trend,
        })