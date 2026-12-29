from datetime import date
from decimal import Decimal

from django.test import TestCase
from django.contrib.auth import get_user_model

from organizations.models import Organization, Zone, Campus
from departments.models import Department, CampusDepartment
from employees.models    import Employee
from .models import(
    PerformanceScheme,
    PerformanceParameter,
    MonthlyPerformanceIssue,
    IssuedParameter,
    EmployeePerformance,
    EmployeePerformanceScore,
)
from .annual_reports import calculate_annual_performance
class AnnualPerformanceTests(TestCase):

    def setUp(self):
        User = get_user_model()

        self.user = User.objects.create_user(
            email="annual.test@example.com",
            password="TestPassword123!",
        )

        self.organization = Organization.objects.create(
            name="Test Trust",
            code="TEST",
        )

        self.zone = Zone.objects.create(
            organization=self.organization,
            name="Test Zone",
            code="TZ",
        )

        self.campus = Campus.objects.create(
            zone=self.zone,
            name="Test Campus",
            code="C1",
        )

        self.department = Department.objects.create(
            name="HIFZ",
            code="HIFZ",
        )

        self.cd = CampusDepartment.objects.create(
            campus=self.campus,
            department=self.department,
        )

        self.employee = Employee.objects.create(
            employee_id="EMP001",
            full_name="Test Employee",
            father_name="Test Father",
            gender="male",
            phone="03001234567",
            designation="Teacher",
            date_joined=date(2026, 6, 15),
            campus_department=self.cd,
        )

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
    def create_score(self, month, marks, evaluation_status="APPROVED"):

        issue = MonthlyPerformanceIssue.objects.create(
            scheme=self.scheme,
            campus_department=self.cd,
            month=month,
            status="ISSUED",
            created_by=self.user,
        )

        issued_parameter = IssuedParameter.objects.create(
            issue=issue,
            parameter=self.parameter,
            max_marks=100,
        )

        evaluation = EmployeePerformance.objects.create(
            employee=self.employee,
            issue=issue,
            status=evaluation_status,
            created_by=self.user,
        )

        EmployeePerformanceScore.objects.create(
            evaluation=evaluation,
            issued_parameter=issued_parameter,
            obtained_marks=marks,
        )
    def test_annual_percentage(self):

        self.create_score(date(2026, 6, 1), 80)
        self.create_score(date(2026, 7, 1), 100)

        result = calculate_annual_performance(
            self.employee,
            "2026-2027",
        )

        self.assertEqual(
            result["percentage"],
            Decimal("90.00"),
        )    
    def test_only_approved_scores(self):

        self.create_score(date(2026, 6, 1), 80)

        self.create_score(
            date(2026, 7, 1),
            20,
            "DRAFT",
        )

        result = calculate_annual_performance(
            self.employee,
            "2026-2027",
        )

        self.assertEqual(
            result["percentage"],
            Decimal("80.00"),
        )
    def test_zero_marks_included(self):

        self.create_score(date(2026, 6, 1), 100)
        self.create_score(date(2026, 7, 1), 0)

        result = calculate_annual_performance(
            self.employee,
            "2026-2027",
        )

        self.assertEqual(
            result["percentage"],
            Decimal("50.00"),
        )
    def test_blank_marks_excluded(self):

        self.create_score(date(2026, 6, 1), 80)
        self.create_score(date(2026, 7, 1), None)

        result = calculate_annual_performance(
            self.employee,
            "2026-2027",
        )

        self.assertEqual(
            result["percentage"],
            Decimal("80.00"),
        )
    def test_month_before_joining_excluded(self):

        self.create_score(date(2026, 5, 1), 20)
        self.create_score(date(2026, 6, 1), 90)

        result = calculate_annual_performance(
            self.employee,
            "2026-2027",
        )

        self.assertEqual(
            result["percentage"],
            Decimal("90.00"),
        )