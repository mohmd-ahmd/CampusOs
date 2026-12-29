from datetime import date

from django.contrib.auth import get_user_model
from django.urls import reverse

from rest_framework.test import APITestCase
from rest_framework import status

from organizations.models import Organization, Zone, Campus
from departments.models import Department, CampusDepartment
from employees.models import Employee, EmployeeTransferHistory

from accounts.models import (
    Permission,
    UserAccessAssignment,
    UserAccessAssignmentPermissions,
)
class EmployeeTests(APITestCase):

    def setUp(self):
        User = get_user_model()

        self.user = User.objects.create_user(
            email="employee.test@example.com",
            password="TestPassword123!",
        )

        self.client.force_authenticate(user=self.user)

        self.url = reverse("employee-list-create")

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

        self.data = {
            "employee_id": "EMP001",
            "full_name": "Test Employee",
            "father_name": "Test Father",
            "gender": "male",
            "phone": "03001234567",
            "designation": "Teacher",
            "date_joined": "2026-04-01",
            "campus_department": self.cd.id,
        }
    def give_permission(self, code):

        permission, _ = Permission.objects.get_or_create(
            code=code,
            defaults={
                "name": code,
                "module": "employees",
            },
        )

        assignment, _ = UserAccessAssignment.objects.get_or_create(
            user=self.user,
            scope_type="CAMPUS",
            campus=self.campus,
        )

        UserAccessAssignmentPermissions.objects.create(
            assignment=assignment,
            permission=permission,
            effect="ALLOW",
        )
    def test_create_employee_with_permission(self):

        self.give_permission("employees.add")

        response = self.client.post(
            self.url,
            self.data,
            format="json",
        )

        self.assertEqual(response.status_code, 201)

        self.assertTrue(
            Employee.objects.filter(
                employee_id="EMP001"
            ).exists()
        )

    def test_create_employee_without_permission(self):

        response = self.client.post(
            self.url,
            self.data,
            format="json",
        )

        self.assertEqual(response.status_code, 403)
    def test_invalid_phone_number(self):

        self.give_permission("employees.add")

        self.data["phone"] = "123456"

        response = self.client.post(
            self.url,
            self.data,
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("phone", response.data)

    def test_future_joining_date(self):

        self.give_permission("employees.add")

        self.data["date_joined"] = "2099-01-01"

        response = self.client.post(
            self.url,
            self.data,
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("date_joined", response.data)

    def test_inactive_department(self):

        self.give_permission("employees.add")

        self.department.is_active = False
        self.department.save()

        response = self.client.post(
            self.url,
            self.data,
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("campus_department", response.data)

    def test_inactive_campus_department(self):

        self.give_permission("employees.add")

        self.cd.is_active = False
        self.cd.save()

        response = self.client.post(
            self.url,
            self.data,
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("campus_department", response.data)
    def create_employee(self):
        data = self.data.copy()
        data["campus_department"] = self.cd

        return Employee.objects.create(**data)

    def test_edit_employee_with_permission(self):
        employee = self.create_employee()
        self.give_permission("employees.edit")

        url = reverse("employee-detail", args=[employee.id])

        response = self.client.patch(
            url,
            {"full_name": "Updated Employee"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        employee.refresh_from_db()
        self.assertEqual(employee.full_name, "Updated Employee")

    def test_edit_employee_without_permission(self):
        employee = self.create_employee()

        url = reverse("employee-detail", args=[employee.id])

        response = self.client.patch(
            url,
            {"full_name": "Updated Employee"},
            format="json",
        )

        self.assertEqual(response.status_code, 404)

        employee.refresh_from_db()
        self.assertEqual(employee.full_name, "Test Employee")

    def test_delete_employee_with_permission(self):
        employee = self.create_employee()
        self.give_permission("employees.delete")

        url = reverse("employee-detail", args=[employee.id])

        response = self.client.delete(url)

        self.assertEqual(response.status_code, 204)
        self.assertFalse(
            Employee.objects.filter(id=employee.id).exists()
        )

    def test_delete_employee_without_permission(self):
        employee = self.create_employee()

        url = reverse("employee-detail", args=[employee.id])

        response = self.client.delete(url)

        self.assertEqual(response.status_code, 404)
        self.assertTrue(
            Employee.objects.filter(id=employee.id).exists()
        )

    def test_transfer_employee_with_permission(self):
        employee = self.create_employee()

        campus2 = Campus.objects.create(
            zone=self.zone,
            name="Campus Two",
            code="C2",
        )

        cd2 = CampusDepartment.objects.create(
            campus=campus2,
            department=self.department,
        )

        self.give_permission("employees.edit")
        self.give_permission("employees.transfer")

        assignment = UserAccessAssignment.objects.create(
            user=self.user,
            scope_type="CAMPUS",
            campus=campus2,
        )

        permission = Permission.objects.get(
            code="employees.transfer"
        )

        UserAccessAssignmentPermissions.objects.create(
            assignment=assignment,
            permission=permission,
            effect="ALLOW",
        )

        url = reverse("employee-detail", args=[employee.id])

        response = self.client.patch(
            url,
            {"campus_department": cd2.id},
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        employee.refresh_from_db()
        self.assertEqual(employee.campus_department, cd2)

        self.assertTrue(
            EmployeeTransferHistory.objects.filter(
                employee=employee,
                from_department=self.cd,
                to_department=cd2,
            ).exists()
        )