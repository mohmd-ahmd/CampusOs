
from django.db import transaction
from django.db.models import Max
from django.core.exceptions import ValidationError
from .models import(
    PerformanceScheme,
    MonthlyPerformanceIssue,
    PerformanceParameter,
    IssuedParameter
)
from departments.models import Department

@transaction.atomic
def create_new_scheme_version(source_scheme_id, created_by):
    # Lock the department to prevent simultaneous version creation.
    source = PerformanceScheme.objects.select_related(
        'department'
    ).get(pk=source_scheme_id)

    Department.objects.select_for_update().get(
        pk=source.department_id
    )

    # Get the latest version for this department and academic year.
    latest_version = PerformanceScheme.objects.filter(
        department=source.department,
        academic_year=source.academic_year
    ).aggregate(max_version=Max('version'))['max_version']

    if not source.department.is_active:
        raise ValidationError(
            "Cannot create a version for an inactive department."
        )

    new_scheme = PerformanceScheme.objects.create(
        department=source.department,
        academic_year=source.academic_year,
        version=latest_version + 1,
        status=PerformanceScheme.Status.DRAFT,
        created_by=created_by
    )

    # Copy all parameters from the selected source version.
    old_parameters = source.parameters.all()

    new_parameters = [
        PerformanceParameter(
            scheme=new_scheme,
            name=parameter.name,
            parameter_type=parameter.parameter_type,
            description=parameter.description,
            max_marks=parameter.max_marks,
            display_order=parameter.display_order,
            is_active=parameter.is_active
        )
        for parameter in old_parameters
    ]

    PerformanceParameter.objects.bulk_create(new_parameters)
    

    return new_scheme

@transaction.atomic
def activate_scheme(scheme_id):
    # Find the scheme and lock its department.
    scheme = PerformanceScheme.objects.select_related(
        'department'
    ).get(pk=scheme_id)

    Department.objects.select_for_update().get(
        pk=scheme.department_id
    )

    # Lock and retrieve the scheme again.
    scheme = PerformanceScheme.objects.select_for_update().get(
        pk=scheme_id
    )

    if scheme.status != PerformanceScheme.Status.DRAFT:
        raise ValidationError(
            "Only draft schemes can be activated."
        )

    if not scheme.department.is_active:
        raise ValidationError(
            "Cannot activate a scheme for an inactive department."
        )

    if not scheme.parameters.filter(is_active=True).exists():
        raise ValidationError(
            "A scheme must have at least one active parameter."
        )

    # Archive the currently active version, if one exists.
    PerformanceScheme.objects.filter(
        department=scheme.department,
        academic_year=scheme.academic_year,
        status=PerformanceScheme.Status.ACTIVE
    ).exclude(
        pk=scheme.pk
    ).update(
        status=PerformanceScheme.Status.ARCHIVED
    )

    # Activate the new version.
    scheme.status = PerformanceScheme.Status.ACTIVE
    scheme.save(update_fields=['status', 'updated_at'])

    return scheme
@transaction.atomic
def issue_monthly_performance(
    campus_department,
    month,
    created_by,
    optional_parameter_ids=None
):

    if optional_parameter_ids is None:
        optional_parameter_ids = []

    # Determine the academic year.
    if month.month >= 4:
        start_year = month.year
    else:
        start_year = month.year - 1

    academic_year = f"{start_year}-{start_year + 1}"

    # Automatically find the active scheme.
    scheme = PerformanceScheme.objects.filter(
        department=campus_department.department,
        academic_year=academic_year,
        status=PerformanceScheme.Status.ACTIVE
    ).first()

    if not scheme:
        raise ValidationError(
            "No active performance scheme exists "
            "for this department and academic year."
        )

    # Create the monthly issue.
    issue = MonthlyPerformanceIssue(
        scheme=scheme,
        campus_department=campus_department,
        month=month,
        created_by=created_by,
        status=MonthlyPerformanceIssue.Status.DRAFT
    )

    issue.full_clean()
    issue.save()

    # Get active parameters.
    parameters = PerformanceParameter.objects.filter(
        scheme=scheme,
        is_active=True
    )

    monthly_parameters = parameters.filter(
        parameter_type=PerformanceParameter.ParameterType.MONTHLY
    )

    optional_parameters = parameters.filter(
        parameter_type=PerformanceParameter.ParameterType.OPTIONAL,
        id__in=optional_parameter_ids
    )

    if optional_parameters.count() != len(set(optional_parameter_ids)):
        raise ValidationError(
            "Invalid optional parameters selected."
        )

    selected_parameters = (
        list(monthly_parameters) +
        list(optional_parameters)
    )

    for parameter in selected_parameters:
        issued_parameter = IssuedParameter(
            issue=issue,
            parameter=parameter,
            max_marks=parameter.max_marks
        )

        issued_parameter.full_clean()
        issued_parameter.save()

    issue.status = MonthlyPerformanceIssue.Status.ISSUED
    issue.save(update_fields=['status', 'updated_at'])

    return issue