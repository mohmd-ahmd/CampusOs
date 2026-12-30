from django.contrib.auth import get_user_model
from django.urls import reverse

from rest_framework.test import APITestCase

from organizations.models import Organization, Zone, Campus
from departments.models import Department, CampusDepartment
from employees.models import Employee, EmployeeTransferHistory

from accounts.models import (
    Permission,
    UserAccessAssignment,
    UserAccessAssignmentPermissions,
)

User = get_user_model()


class EmployeeSecurityTests(APITestCase):

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            email="employee.security@example.com",
            password="TestPassword123!",
        )

        cls.main_hr = User.objects.create_user(
            email="mainhr.employee@example.com",
            password="TestPassword123!",
            is_main_hr=True,
        )

        cls.organization = Organization.objects.create(
            name="Test Trust",
            code="TEST",
        )

        cls.zone1 = Zone.objects.create(
            organization=cls.organization,
            name="Zone One",
            code="Z1",
        )

        cls.zone2 = Zone.objects.create(
            organization=cls.organization,
            name="Zone Two",
            code="Z2",
        )

        cls.campus1 = Campus.objects.create(
            zone=cls.zone1,
            name="Campus One",
            code="C1",
        )

        cls.campus2 = Campus.objects.create(
            zone=cls.zone1,
            name="Campus Two",
            code="C2",
        )

        cls.campus3 = Campus.objects.create(
            zone=cls.zone2,
            name="Campus Three",
            code="C3",
        )

        cls.hifz = Department.objects.create(
            name="HIFZ",
            code="HIFZ",
        )

        cls.roza = Department.objects.create(
            name="ROZA",
            code="ROZA",
        )

        cls.cd1 = CampusDepartment.objects.create(
            campus=cls.campus1,
            department=cls.hifz,
        )

        cls.cd2 = CampusDepartment.objects.create(
            campus=cls.campus1,
            department=cls.roza,
        )

        cls.cd3 = CampusDepartment.objects.create(
            campus=cls.campus2,
            department=cls.hifz,
        )

        cls.cd4 = CampusDepartment.objects.create(
            campus=cls.campus3,
            department=cls.hifz,
        )

        cls.emp1 = cls.create_employee("EMP001", cls.cd1)
        cls.emp2 = cls.create_employee("EMP002", cls.cd2)
        cls.emp3 = cls.create_employee("EMP003", cls.cd3)
        cls.emp4 = cls.create_employee("EMP004", cls.cd4)

    @classmethod
    def create_employee(cls, employee_id, department):
        return Employee.objects.create(
            employee_id=employee_id,
            full_name="Test Employee",
            father_name="Test Father",
            gender="male",
            phone="03001234567",
            designation="Teacher",
            date_joined="2026-04-01",
            campus_department=department,
        )

    def assign_permission(
        self,
        code,
        scope_type,
        effect="ALLOW",
        **scope,
    ):
        permission, _ = Permission.objects.get_or_create(
            code=code,
            defaults={
                "name": code,
                "module": "employees",
            },
        )

        assignment, _ = (
            UserAccessAssignment.objects.get_or_create(
                user=self.user,
                scope_type=scope_type,
                **scope,
            )
        )

        UserAccessAssignmentPermissions.objects.create(
            assignment=assignment,
            permission=permission,
            effect=effect,
        )

        return assignment

    def setUp(self):
        self.client.force_authenticate(user=self.user)
        self.list_url = reverse("employee-list-create")

    def detail_url(self, employee):
        return reverse(
            "employee-detail",
            args=[employee.id],
        )

    def test_unauthenticated_access_is_blocked(self):
        self.client.force_authenticate(user=None)

        response = self.client.get(self.list_url)

        self.assertIn(response.status_code, [401, 403])

    def test_campus_access_is_isolated(self):
        self.assign_permission(
            "employees.view",
            "CAMPUS",
            campus=self.campus1,
        )

        for employee in [self.emp1, self.emp2]:
            response = self.client.get(
                self.detail_url(employee)
            )
            self.assertEqual(response.status_code, 200)

        for employee in [self.emp3, self.emp4]:
            response = self.client.get(
                self.detail_url(employee)
            )
            self.assertEqual(response.status_code, 404)

    def test_zone_access_is_isolated(self):
        self.assign_permission(
            "employees.view",
            "ZONE",
            zone=self.zone1,
        )

        for employee in [self.emp1, self.emp2, self.emp3]:
            response = self.client.get(
                self.detail_url(employee)
            )
            self.assertEqual(response.status_code, 200)

        response = self.client.get(
            self.detail_url(self.emp4)
        )

        self.assertEqual(response.status_code, 404)

    def test_department_access_is_isolated(self):
        self.assign_permission(
            "employees.view",
            "DEPARTMENT",
            campus_department=self.cd1,
        )

        response = self.client.get(
            self.detail_url(self.emp1)
        )
        self.assertEqual(response.status_code, 200)

        for employee in [self.emp2, self.emp3, self.emp4]:
            response = self.client.get(
                self.detail_url(employee)
            )
            self.assertEqual(response.status_code, 404)

    def test_unauthorized_creation_is_blocked(self):
        data = {
            "employee_id": "EMP005",
            "full_name": "New Employee",
            "father_name": "Test Father",
            "gender": "male",
            "phone": "03001234567",
            "designation": "Teacher",
            "date_joined": "2026-04-01",
            "campus_department": self.cd1.id,
        }

        response = self.client.post(
            self.list_url,
            data,
            format="json",
        )

        self.assertEqual(response.status_code, 403)

        self.assertFalse(
            Employee.objects.filter(
                employee_id="EMP005"
            ).exists()
        )

    def test_unauthorized_edit_is_blocked(self):
        response = self.client.patch(
            self.detail_url(self.emp1),
            {"full_name": "Unauthorized Update"},
            format="json",
        )

        self.assertEqual(response.status_code, 404)

        self.emp1.refresh_from_db()
        self.assertEqual(
            self.emp1.full_name,
            "Test Employee",
        )

    def test_unauthorized_delete_is_blocked(self):
        response = self.client.delete(
            self.detail_url(self.emp1)
        )

        self.assertEqual(response.status_code, 404)

        self.assertTrue(
            Employee.objects.filter(
                id=self.emp1.id
            ).exists()
        )

    def test_transfer_requires_destination_permission(self):
        self.assign_permission(
            "employees.edit",
            "CAMPUS",
            campus=self.campus1,
        )

        self.assign_permission(
            "employees.transfer",
            "CAMPUS",
            campus=self.campus1,
        )

        response = self.client.patch(
            self.detail_url(self.emp1),
            {"campus_department": self.cd3.id},
            format="json",
        )

        self.assertEqual(response.status_code, 403)

        self.emp1.refresh_from_db()

        self.assertEqual(
            self.emp1.campus_department,
            self.cd1,
        )

        self.assertFalse(
            EmployeeTransferHistory.objects.filter(
                employee=self.emp1
            ).exists()
        )

    def test_deny_overrides_allow(self):
        self.assign_permission(
            "employees.view",
            "TRUST",
            organization=self.organization,
        )

        self.assign_permission(
            "employees.view",
            "DEPARTMENT",
            effect="DENY",
            campus_department=self.cd1,
        )

        response = self.client.get(
            self.detail_url(self.emp1)
        )
        self.assertEqual(response.status_code, 404)

        response = self.client.get(
            self.detail_url(self.emp2)
        )
        self.assertEqual(response.status_code, 200)

    def test_main_hr_can_access_all_employees(self):
        self.client.force_authenticate(
            user=self.main_hr
        )

        for employee in [
            self.emp1,
            self.emp2,
            self.emp3,
            self.emp4,
        ]:
            response = self.client.get(
                self.detail_url(employee)
            )
            self.assertEqual(response.status_code, 200)

    def test_transfer_history_is_isolated(self):
        self.assign_permission(
            "employees.view",
            "CAMPUS",
            campus=self.campus1,
        )

        url = reverse(
            "employee-transfer-history",
            args=[self.emp4.id],
        )

        response = self.client.get(url)

        self.assertEqual(response.status_code, 404)

    def test_inactive_assignment_is_ignored(self):
        assignment = self.assign_permission(
            "employees.view",
            "CAMPUS",
            campus=self.campus1,
        )

        assignment.is_active = False
        assignment.save()

        response = self.client.get(
            self.detail_url(self.emp1)
        )

        self.assertEqual(response.status_code, 404)