import re
from decimal import Decimal

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status

from employees.models import Employee
from accounts.services.authorization import has_permission

from .annual_reports import calculate_annual_performance


class DepartmentPerformanceSummaryAPIView(APIView):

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

        start_year, end_year = map(
            int, academic_year.split("-")
        )

        if end_year != start_year + 1:
            return Response(
                {"error": "Invalid academic year range."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        campus_id = request.query_params.get("campus_id")
        department_id = request.query_params.get("department_id")

        employees = Employee.objects.select_related(
            "campus_department__department",
            "campus_department__campus",
        )

        if campus_id:
            employees = employees.filter(
                campus_department__campus_id=campus_id
            )

        if department_id:
            employees = employees.filter(
                campus_department__department_id=department_id
            )

        departments = {}

        for employee in employees:

            if not has_permission(
                request.user,
                "performance.view",
                campus_department=employee.campus_department,
            ):
                continue

            report = calculate_annual_performance(
                employee,
                academic_year,
            )

            if report["total_maximum"] == 0:
                continue

            department = employee.campus_department.department
            percentage = report["percentage"]

            if department.id not in departments:

                departments[department.id] = {
                    "department_id": department.id,
                    "department_name": department.name,
                    "total_employees": 0,
                    "percentage_sum": Decimal("0.00"),
                    "highest_percentage": percentage,
                    "lowest_percentage": percentage,
                }

            data = departments[department.id]

            data["total_employees"] += 1
            data["percentage_sum"] += percentage

            data["highest_percentage"] = max(
                data["highest_percentage"],
                percentage,
            )

            data["lowest_percentage"] = min(
                data["lowest_percentage"],
                percentage,
            )

        summary = []

        for data in departments.values():

            average = (
                data["percentage_sum"] / data["total_employees"]
            )

            summary.append({
                "department_id": data["department_id"],
                "department_name": data["department_name"],
                "total_employees": data["total_employees"],
                "average_percentage": round(average, 2),
                "highest_percentage": data["highest_percentage"],
                "lowest_percentage": data["lowest_percentage"],
            })

        summary.sort(
            key=lambda item: item["average_percentage"],
            reverse=True,
        )

        return Response({
            "academic_year": academic_year,
            "total_departments": len(summary),
            "department_summary": summary,
        })