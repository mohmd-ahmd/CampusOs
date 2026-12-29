from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.urls import reverse

from rest_framework.test import APITestCase
from rest_framework import status

from organizations.models import Organization, Zone, Campus
from departments.models import Department, CampusDepartment
from employees.models import Employee

from accounts.models import (
    Permission,
    UserAccessAssignment,
    UserAccessAssignmentPermissions,
)

from .models import (
    PerformanceScheme,
    PerformanceParameter,
    MonthlyPerformanceIssue,
    IssuedParameter,
    EmployeePerformance,
    EmployeePerformanceScore,
)


class PerformanceDashboardTests(APITestCase):

    def setUp(self):
        User = get_user_model()

        self.user = User.objects.create_user(
            email="dashboard.test@example.com",
            password="TestPassword123!",
        )

        self.client.force_authenticate(user=self.user)
        self.url = reverse("performance-dashboard")

        # Create organization
        self.organization = Organization.objects.create(
            name="Test Trust",
            code="TEST",
        )

        self.zone = Zone.objects.create(
            organization=self.organization,
            name="Test Zone",
            code="TZ",
        )

        # Create two campuses
        self.campus1 = Campus.objects.create(
            zone=self.zone,
            name="Campus One",
            code="C1",
        )

        self.campus2 = Campus.objects.create(
            zone=self.zone,
            name="Campus Two",
            code="C2",
        )

        self.department = Department.objects.create(
            name="HIFZ",
            code="HIFZ",
        )

        self.cd1 = CampusDepartment.objects.create(
            campus=self.campus1,
            department=self.department,
        )

        self.cd2 = CampusDepartment.objects.create(
            campus=self.campus2,
            department=self.department,
        )

        # Give permission for Campus One only
        permission, _ = Permission.objects.get_or_create(
            code="performance.view",
            defaults={
                "name": "View Performance",
                "module": "performance",
            },
        )

        assignment = UserAccessAssignment.objects.create(
            user=self.user,
            scope_type="CAMPUS",
            campus=self.campus1,
        )

        UserAccessAssignmentPermissions.objects.create(
            assignment=assignment,
            permission=permission,
            effect="ALLOW",
        )

        # Create performance scheme
        self.scheme = PerformanceScheme.objects.create(
            department=self.department,
            academic_year="2026-2027",
            status="ACTIVE",
            created_by=self.user,
        )

        self.parameter = PerformanceParameter.objects.create(
            scheme=self.scheme,
            name="Teaching Quality",
            max_marks=100,
        )

        # Create monthly issues
        self.issue1 = MonthlyPerformanceIssue.objects.create(
            scheme=self.scheme,
            campus_department=self.cd1,
            month=date(2026, 12, 1),
            status="ISSUED",
            created_by=self.user,
        )

        self.issue2 = MonthlyPerformanceIssue.objects.create(
            scheme=self.scheme,
            campus_department=self.cd2,
            month=date(2026, 12, 1),
            status="ISSUED",
            created_by=self.user,
        )

        self.ip1 = IssuedParameter.objects.create(
            issue=self.issue1,
            parameter=self.parameter,
            max_marks=100,
        )

        self.ip2 = IssuedParameter.objects.create(
            issue=self.issue2,
            parameter=self.parameter,
            max_marks=100,
        )

        # Create employees and approved scores
        self.create_employee_score(
            "EMP001", "Employee One", self.cd1,
            self.issue1, self.ip1, 95
        )

        self.create_employee_score(
            "EMP002", "Employee Two", self.cd1,
            self.issue1, self.ip1, 89
        )

        self.create_employee_score(
            "EMP003", "Employee Three", self.cd2,
            self.issue2, self.ip2, 70
        )

    def create_employee_score(
        self, employee_id, name, campus_department,
        issue, issued_parameter, marks
    ):
        employee = Employee.objects.create(
            employee_id=employee_id,
            full_name=name,
            father_name="Test Father",
            gender="male",
            phone="03001234567",
            designation="Teacher",
            date_joined=date(2026, 4, 1),
            campus_department=campus_department,
        )

        evaluation = EmployeePerformance.objects.create(
            employee=employee,
            issue=issue,
            status="APPROVED",
            created_by=self.user,
        )

        EmployeePerformanceScore.objects.create(
            evaluation=evaluation,
            issued_parameter=issued_parameter,
            obtained_marks=marks,
        )

    def test_missing_academic_year(self):
        response = self.client.get(self.url)

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_invalid_academic_year_range(self):
        response = self.client.get(
            self.url,
            {"academic_year": "2026-2028"},
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_unauthenticated_request(self):
        self.client.force_authenticate(user=None)

        response = self.client.get(
            self.url,
            {"academic_year": "2026-2027"},
        )

        self.assertIn(
            response.status_code,
            [
                status.HTTP_401_UNAUTHORIZED,
                status.HTTP_403_FORBIDDEN,
            ],
        )

    def test_dashboard_calculations(self):
        response = self.client.get(
            self.url,
            {"academic_year": "2026-2027"},
        )

        self.assertEqual(response.status_code, 200)

        data = response.data

        self.assertEqual(data["total_evaluated_employees"], 2)
        self.assertEqual(data["average_percentage"], Decimal("92"))
        self.assertEqual(data["highest_percentage"], Decimal("95"))
        self.assertEqual(data["lowest_percentage"], Decimal("89"))

        self.assertEqual(
            data["top_employees"][0]["employee_id"],
            "EMP001",
        )

        self.assertEqual(
            data["top_employees"][1]["employee_id"],
            "EMP002",
        )

        self.assertEqual(
            data["department_summary"][0]["average_percentage"],
            Decimal("92"),
        )

    def test_unauthorized_campus(self):
        response = self.client.get(
            self.url,
            {
                "academic_year": "2026-2027",
                "campus_id": self.campus2.id,
            },
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.data["total_evaluated_employees"],
            0,
        )

        self.assertEqual(response.data["top_employees"], [])

    def test_academic_year_filter(self):
        response = self.client.get(
            self.url,
            {"academic_year": "2027-2028"},
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.data["total_evaluated_employees"],
            0,
        )