from datetime import date

from django.contrib.auth import get_user_model
from django.urls import reverse

from rest_framework.test import APITestCase
from rest_framework import status

from organizations.models import Organization, Zone, Campus
from departments.models import Department, CampusDepartment
from employees.models import Employee
from .models import EmployeePerformanceRejection
from .models import (
    PerformanceScheme,
    PerformanceParameter,
    MonthlyPerformanceIssue,
    IssuedParameter,
    EmployeePerformance,
    EmployeePerformanceScore,
)
from accounts.models import (
    Permission,
    UserAccessAssignment,
    UserAccessAssignmentPermissions,
)
from accounts.models import (
    Permission,
    UserAccessAssignment,
    UserAccessAssignmentPermissions,
)

User = get_user_model()


class EmployeePerformanceTests(APITestCase):

    def setUp(self):

        # Main HR account
        self.user = User.objects.create_user(
            email="hr@test.com",
            password="TestPass123",
            is_main_hr=True,
        )

        self.client.force_authenticate(user=self.user)

        # Organization structure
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
            code="TC",
        )

        self.department = Department.objects.create(
            name="HIFZ",
            code="HIFZ",
        )

        self.campus_department = CampusDepartment.objects.create(
            campus=self.campus,
            department=self.department,
        )

        # Employee
        self.employee = Employee.objects.create(
            employee_id="TEST001",
            full_name="Test Employee",
            father_name="Test Father",
            gender="male",
            phone="03001234567",
            designation="Teacher",
            date_joined=date(2026, 4, 1),
            campus_department=self.campus_department,
        )

        # Active performance scheme
        self.scheme = PerformanceScheme.objects.create(
            department=self.department,
            academic_year="2026-2027",
            status="ACTIVE",
            created_by=self.user,
        )

        # Performance parameter
        self.parameter = PerformanceParameter.objects.create(
            scheme=self.scheme,
            name="Teaching Quality",
            max_marks=100,
        )

        # Monthly issue
        self.issue = MonthlyPerformanceIssue.objects.create(
            scheme=self.scheme,
            campus_department=self.campus_department,
            month=date(2026, 12, 1),
            status="ISSUED",
            created_by=self.user,
        )

        self.issued_parameter = IssuedParameter.objects.create(
            issue=self.issue,
            parameter=self.parameter,
            max_marks=100,
        )
    def test_create_evaluation(self):

        url = reverse("employee-performance-create")

        data = {
            "employee": self.employee.id,
            "issue": self.issue.id,
        }

        response = self.client.post(url, data, format="json")

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data,
        )

        self.assertEqual(
            EmployeePerformance.objects.count(),
            1,
        )

        evaluation = EmployeePerformance.objects.first()

        self.assertEqual(
            evaluation.status,
            "DRAFT",
        )
    def test_add_performance_marks(self):

        evaluation = EmployeePerformance.objects.create(
            employee=self.employee,
            issue=self.issue,
            status="DRAFT",
            created_by=self.user,
        )

        url = reverse("employee-performance-score-create")

        data = {
            "evaluation": evaluation.id,
            "issued_parameter": self.issued_parameter.id,
            "obtained_marks": 85,
        }

        response = self.client.post(url, data, format="json")

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data,
        )

        self.assertEqual(
            EmployeePerformanceScore.objects.count(),
            1,
        )
    def test_marks_cannot_exceed_maximum(self):

        evaluation = EmployeePerformance.objects.create(
            employee=self.employee,
            issue=self.issue,
            status="DRAFT",
            created_by=self.user,
        )

        url = reverse("employee-performance-score-create")

        data = {
            "evaluation": evaluation.id,
            "issued_parameter": self.issued_parameter.id,
            "obtained_marks": 120,
        }

        response = self.client.post(url, data, format="json")

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
            response.data,
        )

        self.assertEqual(
            EmployeePerformanceScore.objects.count(),
            0,
        )
    def test_cannot_submit_without_marks(self):

        evaluation = EmployeePerformance.objects.create(
            employee=self.employee,
            issue=self.issue,
            status="DRAFT",
            created_by=self.user,
        )

        url = reverse(
            "employee-performance-submit",
            kwargs={"pk": evaluation.id},
        )

        response = self.client.post(url, format="json")

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
            response.data,
        )

        evaluation.refresh_from_db()

        self.assertEqual(evaluation.status, "DRAFT")


    def test_submit_evaluation_with_marks(self):

        evaluation = EmployeePerformance.objects.create(
            employee=self.employee,
            issue=self.issue,
            status="DRAFT",
            created_by=self.user,
        )

        EmployeePerformanceScore.objects.create(
            evaluation=evaluation,
            issued_parameter=self.issued_parameter,
            obtained_marks=85,
        )

        url = reverse(
            "employee-performance-submit",
            kwargs={"pk": evaluation.id},
        )

        response = self.client.post(url, format="json")

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        evaluation.refresh_from_db()

        self.assertEqual(evaluation.status, "SUBMITTED")


    def test_approve_evaluation(self):

        evaluation = EmployeePerformance.objects.create(
            employee=self.employee,
            issue=self.issue,
            status="SUBMITTED",
            created_by=self.user,
        )

        url = reverse(
            "employe-performance-approve",
            kwargs={"pk": evaluation.id},
        )

        response = self.client.post(url, format="json")

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        evaluation.refresh_from_db()

        self.assertEqual(evaluation.status, "APPROVED")
    def test_reject_evaluation(self):

        evaluation = EmployeePerformance.objects.create(
            employee=self.employee,
            issue=self.issue,
            status="SUBMITTED",
            created_by=self.user,
        )

        url = reverse(
            "employee-performance-reject",
            kwargs={"pk": evaluation.id},
        )

        data = {
            "reason": "Incorrect attendance marks.",
        }

        response = self.client.post(url, data, format="json")

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        evaluation.refresh_from_db()

        self.assertEqual(evaluation.status, "REJECTED")

        self.assertEqual(
            EmployeePerformanceRejection.objects.count(),
            1,
        )
    def test_reopen_rejected_evaluation(self):

        evaluation = EmployeePerformance.objects.create(
            employee=self.employee,
            issue=self.issue,
            status="REJECTED",
            created_by=self.user,
        )

        url = reverse(
            "employee-performance-reopen",
            kwargs={"pk": evaluation.id},
        )

        response = self.client.post(url, format="json")

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        evaluation.refresh_from_db()

        self.assertEqual(evaluation.status, "DRAFT")
    def test_cannot_update_submitted_marks(self):

        evaluation = EmployeePerformance.objects.create(
            employee=self.employee,
            issue=self.issue,
            status="DRAFT",
            created_by=self.user,
        )

        score = EmployeePerformanceScore.objects.create(
            evaluation=evaluation,
            issued_parameter=self.issued_parameter,
            obtained_marks=85,
        )

        evaluation.status = "SUBMITTED"
        evaluation.save()

        url = reverse(
            "employee-performance-score-update",
            kwargs={"pk": score.id},
        )

        response = self.client.patch(
            url,
            {"obtained_marks": 95},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
            response.data,
        )

        score.refresh_from_db()

        self.assertEqual(score.obtained_marks, 85)
    def test_user_without_permission_cannot_submit(self):

        normal_user = User.objects.create_user(
            email="staff@test.com",
            password="TestPass123",
        )

        self.client.force_authenticate(user=normal_user)

        evaluation = EmployeePerformance.objects.create(
            employee=self.employee,
            issue=self.issue,
            status="DRAFT",
            created_by=self.user,
        )

        EmployeePerformanceScore.objects.create(
            evaluation=evaluation,
            issued_parameter=self.issued_parameter,
            obtained_marks=85,
        )

        url = reverse(
            "employee-performance-submit",
            kwargs={"pk": evaluation.id},
        )

        response = self.client.post(url, format="json")

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
            response.data,
        )

        evaluation.refresh_from_db()

        self.assertEqual(evaluation.status, "DRAFT")
    def test_user_without_permission_cannot_approve(self):

        normal_user = User.objects.create_user(
            email="staff@test.com",
            password="TestPass123",
        )

        self.client.force_authenticate(user=normal_user)

        evaluation = EmployeePerformance.objects.create(
            employee=self.employee,
            issue=self.issue,
            status="SUBMITTED",
            created_by=self.user,
        )

        url = reverse(
            "employe-performance-approve",
            kwargs={"pk": evaluation.id},
        )

        response = self.client.post(url, format="json")

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
            response.data,
        )

        evaluation.refresh_from_db()

        self.assertEqual(evaluation.status, "SUBMITTED")
    def test_user_can_approve_in_assigned_campus(self):

        staff = User.objects.create_user(
            email="campus@test.com",
            password="TestPass123",
        )

        permission, _ = Permission.objects.get_or_create(
            code="performance.approve",
            defaults={
                "name": "Approve Performance",
                "module": "performance",
            },
        )

        assignment = UserAccessAssignment.objects.create(
            user=staff,
            scope_type="CAMPUS",
            campus=self.campus,
        )

        UserAccessAssignmentPermissions.objects.create(
            assignment=assignment,
            permission=permission,
            effect="ALLOW",
        )

        evaluation = EmployeePerformance.objects.create(
            employee=self.employee,
            issue=self.issue,
            status="SUBMITTED",
            created_by=self.user,
        )

        self.client.force_authenticate(user=staff)

        url = reverse(
            "employe-performance-approve",
            kwargs={"pk": evaluation.id},
        )

        response = self.client.post(url, format="json")

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        evaluation.refresh_from_db()

        self.assertEqual(evaluation.status, "APPROVED")
    def test_user_cannot_approve_other_campus(self):

        staff = User.objects.create_user(
            email="campus@test.com",
            password="TestPass123",
        )

        other_campus = Campus.objects.create(
            zone=self.zone,
            name="Other Campus",
            code="OC",
        )

        permission, _ = Permission.objects.get_or_create(
            code="performance.approve",
            defaults={
                "name": "Approve Performance",
                "module": "performance",
            },
        )

        assignment = UserAccessAssignment.objects.create(
            user=staff,
            scope_type="CAMPUS",
            campus=other_campus,
        )

        UserAccessAssignmentPermissions.objects.create(
            assignment=assignment,
            permission=permission,
            effect="ALLOW",
        )

        evaluation = EmployeePerformance.objects.create(
            employee=self.employee,
            issue=self.issue,
            status="SUBMITTED",
            created_by=self.user,
        )

        self.client.force_authenticate(user=staff)

        url = reverse(
            "employe-performance-approve",
            kwargs={"pk": evaluation.id},
        )

        response = self.client.post(url, format="json")

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
            response.data,
        )

        evaluation.refresh_from_db()

        self.assertEqual(evaluation.status, "SUBMITTED")
    def test_zone_user_can_approve_within_zone(self):

        staff = User.objects.create_user(
            email="zone@test.com",
            password="TestPass123",
        )

        permission, _ = Permission.objects.get_or_create(
            code="performance.approve",
            defaults={
                "name": "Approve Performance",
                "module": "performance",
            },
        )

        assignment = UserAccessAssignment.objects.create(
            user=staff,
            scope_type="ZONE",
            zone=self.zone,
        )

        UserAccessAssignmentPermissions.objects.create(
            assignment=assignment,
            permission=permission,
            effect="ALLOW",
        )

        evaluation = EmployeePerformance.objects.create(
            employee=self.employee,
            issue=self.issue,
            status="SUBMITTED",
            created_by=self.user,
        )

        self.client.force_authenticate(user=staff)

        url = reverse(
            "employe-performance-approve",
            kwargs={"pk": evaluation.id},
        )

        response = self.client.post(url, format="json")

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        evaluation.refresh_from_db()

        self.assertEqual(evaluation.status, "APPROVED")
    def test_zone_user_cannot_approve_outside_zone(self):

        staff = User.objects.create_user(
            email="zone@test.com",
            password="TestPass123",
        )

        other_zone = Zone.objects.create(
            organization=self.organization,
            name="Other Zone",
            code="OZ",
        )

        permission, _ = Permission.objects.get_or_create(
            code="performance.approve",
            defaults={
                "name": "Approve Performance",
                "module": "performance",
            },
        )

        assignment = UserAccessAssignment.objects.create(
            user=staff,
            scope_type="ZONE",
            zone=other_zone,
        )

        UserAccessAssignmentPermissions.objects.create(
            assignment=assignment,
            permission=permission,
            effect="ALLOW",
        )

        evaluation = EmployeePerformance.objects.create(
            employee=self.employee,
            issue=self.issue,
            status="SUBMITTED",
            created_by=self.user,
        )

        self.client.force_authenticate(user=staff)

        url = reverse(
            "employe-performance-approve",
            kwargs={"pk": evaluation.id},
        )

        response = self.client.post(url, format="json")

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
            response.data,
        )

        evaluation.refresh_from_db()

        self.assertEqual(evaluation.status, "SUBMITTED")
    def test_trust_user_can_approve(self):

        staff = User.objects.create_user(
            email="trust@test.com",
            password="TestPass123",
        )

        permission, _ = Permission.objects.get_or_create(
            code="performance.approve",
            defaults={
                "name": "Approve Performance",
                "module": "performance",
            },
        )

        assignment = UserAccessAssignment.objects.create(
            user=staff,
            scope_type="TRUST",
            organization=self.organization,
        )

        UserAccessAssignmentPermissions.objects.create(
            assignment=assignment,
            permission=permission,
            effect="ALLOW",
        )

        evaluation = EmployeePerformance.objects.create(
            employee=self.employee,
            issue=self.issue,
            status="SUBMITTED",
            created_by=self.user,
        )

        self.client.force_authenticate(user=staff)

        url = reverse(
            "employe-performance-approve",
            kwargs={"pk": evaluation.id},
        )

        response = self.client.post(url, format="json")

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        evaluation.refresh_from_db()
        self.assertEqual(evaluation.status, "APPROVED")
    def test_campus_deny_overrides_trust_allow(self):

        staff = User.objects.create_user(
            email="staff@test.com",
            password="TestPass123",
        )

        permission, _ = Permission.objects.get_or_create(
            code="performance.approve",
            defaults={
                "name": "Approve Performance",
                "module": "performance",
            },
        )

        trust_assignment = UserAccessAssignment.objects.create(
            user=staff,
            scope_type="TRUST",
            organization=self.organization,
        )

        UserAccessAssignmentPermissions.objects.create(
            assignment=trust_assignment,
            permission=permission,
            effect="ALLOW",
        )

        campus_assignment = UserAccessAssignment.objects.create(
            user=staff,
            scope_type="CAMPUS",
            campus=self.campus,
        )

        UserAccessAssignmentPermissions.objects.create(
            assignment=campus_assignment,
            permission=permission,
            effect="DENY",
        )

        evaluation = EmployeePerformance.objects.create(
            employee=self.employee,
            issue=self.issue,
            status="SUBMITTED",
            created_by=self.user,
        )

        self.client.force_authenticate(user=staff)

        url = reverse(
            "employe-performance-approve",
            kwargs={"pk": evaluation.id},
        )

        response = self.client.post(url, format="json")

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
            response.data,
        )

        evaluation.refresh_from_db()
        self.assertEqual(evaluation.status, "SUBMITTED")