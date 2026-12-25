import re

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status

from employees.models import Employee
from accounts.services.authorization import has_permission

from .annual_reports import calculate_annual_performance


class AnnualPerformanceRankingAPIView(APIView):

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

        rankings = []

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

        rankings.append({
            "employee_id": employee.employee_id,
            "full_name": employee.full_name,
            "campus_id": employee.campus_department.campus_id,
            "campus_name": employee.campus_department.campus.name,
            "department_id": employee.campus_department.department_id,
            "department_name": employee.campus_department.department.name,
            "total_obtained": report["total_obtained"],
            "total_maximum": report["total_maximum"],
            "percentage": report["percentage"],
        })

        rankings.sort(
            key=lambda item: item["percentage"],
            reverse=True,
        )

        previous_percentage = None
        rank = 0

        for item in rankings:

            if item["percentage"] != previous_percentage:
                rank += 1

            item["rank"] = rank
            previous_percentage = item["percentage"]

        return Response({
            "academic_year": academic_year,
            "total_employees": len(rankings),
            "rankings": rankings,
        })