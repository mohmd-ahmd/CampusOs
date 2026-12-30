from django.contrib.auth import get_user_model
from django.test import TestCase

from accounts.models import (
    Permission,
    UserAccessAssignment,
    UserAccessAssignmentPermissions,
)

from accounts.services.authorization import has_permission

from organizations.models import (
    Organization,
    Zone,
    Campus,
)

from departments.models import (
    Department,
    CampusDepartment,
)

User = get_user_model()


class ScopedPermissionTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.user = User.objects.create_user(
            email="scope.test@example.com",
            password="TestPassword123!"
        )

        cls.main_hr = User.objects.create_user(
            email="mainhr.scope@example.com",
            password="TestPassword123!",
            is_main_hr=True
        )

        cls.organization = Organization.objects.create(
            name="Test Trust",
            code="TEST"
        )

        cls.zone1 = Zone.objects.create(
            organization=cls.organization,
            name="Zone One",
            code="Z1"
        )

        cls.zone2 = Zone.objects.create(
            organization=cls.organization,
            name="Zone Two",
            code="Z2"
        )

        cls.campus1 = Campus.objects.create(
            zone=cls.zone1,
            name="Campus One",
            code="C1"
        )

        cls.campus2 = Campus.objects.create(
            zone=cls.zone1,
            name="Campus Two",
            code="C2"
        )

        cls.campus3 = Campus.objects.create(
            zone=cls.zone2,
            name="Campus Three",
            code="C3"
        )

        cls.permission = Permission.objects.create(
            code="organizations.test",
            name="Test Permission",
            module="organizations"
        )

    def assign_permission(
        self,
        scope_type,
        effect="ALLOW",
        **scope
    ):

        assignment = UserAccessAssignment.objects.create(
            user=self.user,
            scope_type=scope_type,
            **scope
        )

        UserAccessAssignmentPermissions.objects.create(
            assignment=assignment,
            permission=self.permission,
            effect=effect
        )

        return assignment

    def test_user_without_permission(self):

        self.assertFalse(
            has_permission(
                self.user,
                self.permission.code,
                campus=self.campus1
            )
        )

    def test_main_hr_has_permission(self):

        self.assertTrue(
            has_permission(
                self.main_hr,
                self.permission.code,
                campus=self.campus1
            )
        )

    def test_trust_level_access(self):

        self.assign_permission(
            UserAccessAssignment.ScopeType.TRUST,
            organization=self.organization
        )

        for campus in [
            self.campus1,
            self.campus2,
            self.campus3
        ]:

            with self.subTest(campus=campus):

                self.assertTrue(
                    has_permission(
                        self.user,
                        self.permission.code,
                        campus=campus
                    )
                )

    def test_zone_level_access(self):

        self.assign_permission(
            UserAccessAssignment.ScopeType.ZONE,
            zone=self.zone1
        )

        self.assertTrue(
            has_permission(
                self.user,
                self.permission.code,
                campus=self.campus1
            )
        )

        self.assertTrue(
            has_permission(
                self.user,
                self.permission.code,
                campus=self.campus2
            )
        )

        self.assertFalse(
            has_permission(
                self.user,
                self.permission.code,
                campus=self.campus3
            )
        )

    def test_campus_level_access(self):

        self.assign_permission(
            UserAccessAssignment.ScopeType.CAMPUS,
            campus=self.campus1
        )

        self.assertTrue(
            has_permission(
                self.user,
                self.permission.code,
                campus=self.campus1
            )
        )

        self.assertFalse(
            has_permission(
                self.user,
                self.permission.code,
                campus=self.campus2
            )
        )

        self.assertFalse(
            has_permission(
                self.user,
                self.permission.code,
                campus=self.campus3
            )
        )

    def test_deny_overrides_allow(self):

        self.assign_permission(
            UserAccessAssignment.ScopeType.TRUST,
            organization=self.organization,
            effect="ALLOW"
        )

        self.assign_permission(
            UserAccessAssignment.ScopeType.CAMPUS,
            campus=self.campus1,
            effect="DENY"
        )

        self.assertFalse(
            has_permission(
                self.user,
                self.permission.code,
                campus=self.campus1
            )
        )

        self.assertTrue(
            has_permission(
                self.user,
                self.permission.code,
                campus=self.campus2
            )
        )

    def test_inactive_assignment_is_ignored(self):

        assignment = self.assign_permission(
            UserAccessAssignment.ScopeType.CAMPUS,
            campus=self.campus1
        )

        assignment.is_active = False
        assignment.save()

        self.assertFalse(
            has_permission(
                self.user,
                self.permission.code,
                campus=self.campus1
            )
        )

    def test_inactive_user_is_denied(self):

        self.assign_permission(
            UserAccessAssignment.ScopeType.CAMPUS,
            campus=self.campus1
        )

        self.user.is_active = False
        self.user.save()

        self.assertFalse(
            has_permission(
                self.user,
                self.permission.code,
                campus=self.campus1
            )
        )

    def test_missing_target_raises_error(self):

        with self.assertRaises(ValueError):

            has_permission(
                self.user,
                self.permission.code
            )

    def test_multiple_targets_raise_error(self):

        with self.assertRaises(ValueError):

            has_permission(
                self.user,
                self.permission.code,
                campus=self.campus1,
                zone=self.zone1
            )

    def test_different_permission_is_denied(self):

        self.assign_permission(
            UserAccessAssignment.ScopeType.CAMPUS,
            campus=self.campus1
        )

        self.assertFalse(
            has_permission(
                self.user,
                "employees.delete",
                campus=self.campus1
            )
        )
    def create_department_data(self):

        self.hifz = Department.objects.create(
            name="HIFZ",
            code="HIFZ"
        )

        self.roza = Department.objects.create(
            name="ROZA",
            code="ROZA"
        )

        self.hifz_campus1 = CampusDepartment.objects.create(
            campus=self.campus1,
            department=self.hifz
        )

        self.roza_campus1 = CampusDepartment.objects.create(
            campus=self.campus1,
            department=self.roza
        )

        self.hifz_campus2 = CampusDepartment.objects.create(
            campus=self.campus2,
            department=self.hifz
        )

    def test_department_specific_access(self):

        self.create_department_data()

        self.assign_permission(
            UserAccessAssignment.ScopeType.DEPARTMENT,
            campus_department=self.hifz_campus1
        )

        self.assertTrue(
            has_permission(
                self.user,
                self.permission.code,
                campus_department=self.hifz_campus1
            )
        )

        self.assertFalse(
            has_permission(
                self.user,
                self.permission.code,
                campus_department=self.roza_campus1
            )
        )

    def test_department_cannot_access_other_campus(self):

        self.create_department_data()

        self.assign_permission(
            UserAccessAssignment.ScopeType.DEPARTMENT,
            campus_department=self.hifz_campus1
        )

        self.assertFalse(
            has_permission(
                self.user,
                self.permission.code,
                campus_department=self.hifz_campus2
            )
        )

    def test_campus_permission_includes_departments(self):

        self.create_department_data()

        self.assign_permission(
            UserAccessAssignment.ScopeType.CAMPUS,
            campus=self.campus1
        )

        self.assertTrue(
            has_permission(
                self.user,
                self.permission.code,
                campus_department=self.hifz_campus1
            )
        )

        self.assertTrue(
            has_permission(
                self.user,
                self.permission.code,
                campus_department=self.roza_campus1
            )
        )

        self.assertFalse(
            has_permission(
                self.user,
                self.permission.code,
                campus_department=self.hifz_campus2
            )
        )

    def test_department_deny_overrides_campus_allow(self):

        self.create_department_data()

        self.assign_permission(
            UserAccessAssignment.ScopeType.CAMPUS,
            campus=self.campus1,
            effect="ALLOW"
        )

        self.assign_permission(
            UserAccessAssignment.ScopeType.DEPARTMENT,
            campus_department=self.hifz_campus1,
            effect="DENY"
        )

        self.assertFalse(
            has_permission(
                self.user,
                self.permission.code,
                campus_department=self.hifz_campus1
            )
        )

        self.assertTrue(
            has_permission(
                self.user,
                self.permission.code,
                campus_department=self.roza_campus1
            )
        )

    def test_inactive_department_assignment_is_ignored(self):

        self.create_department_data()

        assignment = self.assign_permission(
            UserAccessAssignment.ScopeType.DEPARTMENT,
            campus_department=self.hifz_campus1
        )

        assignment.is_active = False
        assignment.save()

        self.assertFalse(
            has_permission(
                self.user,
                self.permission.code,
                campus_department=self.hifz_campus1
            )
        )    