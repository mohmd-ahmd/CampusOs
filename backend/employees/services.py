
from django.db.models import Q

from .models import Employee

from accounts.models import (
    UserAccessAssignment,
    UserAccessAssignmentPermissions,
)


def get_accessible_employees(user, permission_code="employees.view"):
    """
    Return only employee records that the user
    is authorized to access.

    Trust assignments include all campuses in that Trust.
    Zone assignments include all campuses in that Zone.
    Campus assignments include all departments in that Campus.
    Department assignments include only their assigned department.

    Any matching DENY overrides matching ALLOW.
    """

    # 1. Reject unauthenticated or inactive users.
    if not user or not user.is_authenticated or not user.is_active:
        return Employee.objects.none()

    # 2. Main HR can access all employee records.
    if user.is_main_hr:
        return Employee.objects.all()

    # 3. Find active assignments with ALLOW.
    allowed_assignments = UserAccessAssignment.objects.filter(
        user=user,
        is_active=True,
        permission_overrides__permission__code=permission_code,
        permission_overrides__effect=(
            UserAccessAssignmentPermissions.Effects.ALLOW
        ),
    )

    # 4. Find active assignments with DENY.
    denied_assignments = UserAccessAssignment.objects.filter(
        user=user,
        is_active=True,
        permission_overrides__permission__code=permission_code,
        permission_overrides__effect=(
            UserAccessAssignmentPermissions.Effects.DENY
        ),
    )

    # 5. Build the organizational scope for ALLOW.
    allowed_scope = Q(pk__in=[])

    for assignment in allowed_assignments:
        if assignment.scope_type == "TRUST":
            allowed_scope |= Q(
                campus_department__campus__zone__organization_id=(
                    assignment.organization_id
                )
            )

        elif assignment.scope_type == "ZONE":
            allowed_scope |= Q(
                campus_department__campus__zone_id=assignment.zone_id
            )

        elif assignment.scope_type == "CAMPUS":
            allowed_scope |= Q(
                campus_department__campus_id=assignment.campus_id
            )

        elif assignment.scope_type == "DEPARTMENT":
            allowed_scope |= Q(
                campus_department_id=assignment.campus_department_id
            )

    # 6. Build the organizational scope for DENY.
    denied_scope = Q(pk__in=[])

    for assignment in denied_assignments:
        if assignment.scope_type == "TRUST":
            denied_scope |= Q(
                campus_department__campus__zone__organization_id=(
                    assignment.organization_id
                )
            )

        elif assignment.scope_type == "ZONE":
            denied_scope |= Q(
                campus_department__campus__zone_id=assignment.zone_id
            )

        elif assignment.scope_type == "CAMPUS":
            denied_scope |= Q(
                campus_department__campus_id=assignment.campus_id
            )

        elif assignment.scope_type == "DEPARTMENT":
            denied_scope |= Q(
                campus_department_id=assignment.campus_department_id
            )

    # 7. Return allowed employees, excluding denied employees.
    return (
        Employee.objects
        .filter(allowed_scope)
        .exclude(denied_scope)
        .distinct()
    )
