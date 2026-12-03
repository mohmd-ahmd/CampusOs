from django.db.models import Q
from accounts.models import(
    UserAccessAssignment,
    UserAccessAssignmentPermissions
)

def has_permission(
        user, 
        permission_code,
        *,
        campus=None,
        zone=None,
        organization=None,
):
    if not user or not user.is_authenticated or not user.is_active:
        return False
    if user.is_main_hr:
        return True
    target = [campus, zone, organization]

    if sum(target is not None for target in target)!=1:
        raise ValueError(
            "Provide exactly one target: Campus, Zone, or organization."
        )

    if campus is not None:
        zone_id = campus.zone_id
        organization_id = campus.zone.organization_id
        campus_id = campus.pk
    elif zone is not None:
        zone_id = zone.pk
        organization_id = zone.organization_id
        campus_id = None
    else: 
        organization_id = organization.pk
        zone_id = None
        campus_id = None

    matching_scopes = Q(
        scope_type=UserAccessAssignment.ScopeType.TRUST,
        organization_id=organization_id,
    )

    if zone_id is not None:
        matching_scopes |= Q(
            scope_type=UserAccessAssignment.ScopeType.ZONE,
            zone_id=zone_id,
        )

    if campus_id is not None:
        matching_scopes |= Q(
            scope_type=UserAccessAssignment.ScopeType.CAMPUS,
            campus_id=campus_id,
        )
    assignments = UserAccessAssignment.objects.filter(
        matching_scopes,
        user=user,
        is_active=True,
    )
    decisions = UserAccessAssignmentPermissions.objects.filter(
        assignment__in=assignments,
        permission__code=permission_code,
    ).values_list("effect",flat=True)

    decisions = list(decisions)

    if not decisions:
        return False
    if UserAccessAssignmentPermissions.Effects.DENY in decisions:
        return False
    return ( 
        UserAccessAssignmentPermissions.Effects.ALLOW in decisions
    )
    