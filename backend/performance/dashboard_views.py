from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status

import re

from .annual_reports import calculate_annual_performance
from employees.models import Employee
from accounts.services.authorization import has_permission


class PerformanceDashboardAPIView(APIView):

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

        employees = Employee.objects.select_related(
            "campus_department__department",
            "campus_department__campus",
        )

        campus_id = request.query_params.get("campus_id")

        if campus_id:
            employees = employees.filter(
                campus_department__campus_id=campus_id
            )

        performance_data = []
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
                    "department_name" : department.name,
                    "total_employees" : 0,
                    "percentage_sum" : 0,
                }       
            data = departments[department.id]
            data["total_employees"] += 1
            data["percentage_sum"] += percentage
            performance_data.append({
                "employee_id": employee.employee_id,
                "full_name": employee.full_name,
                "campus": employee.campus_department.campus.name,
                "department": employee.campus_department.department.name,
                "percentage": report["percentage"],
            })

        performance_data.sort(
            key=lambda item: item["percentage"],
            reverse=True,
        )

        percentages = [
            item["percentage"]
            for item in performance_data
        ]

        total_employees = len(performance_data)

        average = (
            sum(percentages) / total_employees
            if total_employees else 0
        )
        department_summary = []

        for department_id, data in departments.items():

            average = (
                data["percentage_sum"] / data["total_employees"]
            )

            department_summary.append({
                "department_id": department_id,
                "department_name": data["department_name"],
                "total_employees": data["total_employees"],
                "average_percentage": round(average, 2),
            })
        return Response({
            "academic_year": academic_year,
            "total_evaluated_employees": total_employees,
            "average_percentage": round(average, 2),
            "highest_percentage": max(percentages, default=0),
            "lowest_percentage": min(percentages, default=0),
            "top_employees": performance_data[:5],
            "department_summary": department_summary,
        })