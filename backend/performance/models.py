
from django.db import models
from employees.models import Employee
from django.conf import settings
from django.db.models import Q
from departments.models import Department
from django.core.exceptions import ValidationError


class PerformanceScheme(models.Model):

    class Status(models.TextChoices):
        DRAFT = 'DRAFT', 'Draft'
        ACTIVE = 'ACTIVE', 'Active'
        ARCHIVED = 'ARCHIVED', 'Archived'

    department = models.ForeignKey(
        Department,
        on_delete=models.PROTECT,
        related_name='performance_schemes'
    )

    academic_year = models.CharField(max_length=9)

    version = models.PositiveSmallIntegerField(default=1)

    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.DRAFT
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='created_performance_schemes'
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['department__name', '-academic_year', '-version']

        constraints = [
            models.UniqueConstraint(
                fields=['department', 'academic_year', 'version'],
                name='unique_department_scheme_version'
            ),
            models.UniqueConstraint(
                fields=['department', 'academic_year'],
                condition=Q(status='ACTIVE'),
                name='one_active_scheme_per_dept_year'
            ),
            models.CheckConstraint(
                condition=Q(version__gte=1),
                name='scheme_version_at_least_one'
            ),
        ]
    def clean(self):
        errors = {}

        if self.department_id and not self.department.is_active:
            errors["department"] = (
                "Cannot create a performance scheme "
                "for an inactive department."
            )

        if self.academic_year:
            try:
                start_year, end_year = map(
                    int, self.academic_year.split("-")
                )

                if end_year != start_year + 1:
                    errors["academic_year"] = (
                        "Academic year must cover two consecutive years."
                    )

            except (ValueError, AttributeError):
                errors["academic_year"] = (
                    "Enter academic year in YYYY-YYYY format, e.g. 2026-2027."
                )

        if errors:
            raise ValidationError(errors)

    def __str__(self):
        return (
            f"{self.department.name} - "
            f"{self.academic_year} - "
            f"Version {self.version}"
        )


class PerformanceParameter(models.Model):
    class ParameterType(models.TextChoices):
        MONTHLY = 'MONTHLY', 'Monthly'
        OPTIONAL = 'OPTIONAL', 'Optional'
    scheme = models.ForeignKey(
        PerformanceScheme,
        on_delete=models.CASCADE,
        related_name='parameters'
    )

    name = models.CharField(max_length=150)
    parameter_type = models.CharField(
        max_length=10,
        choices=ParameterType.choices,
        default=ParameterType.MONTHLY
    )

    description = models.TextField(blank=True)

    max_marks = models.DecimalField(
        max_digits=7,
        decimal_places=2
    )

    display_order = models.PositiveIntegerField(default=0)

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['display_order', 'id']

        constraints = [
            models.UniqueConstraint(
                fields=['scheme', 'name'],
                name='unique_parameter_name_per_scheme'
            ),
            models.CheckConstraint(
                condition=Q(max_marks__gt=0),
                name='parameter_max_marks_positive'
            ),
        ]

    def __str__(self):
        return f"{self.name} ({self.max_marks} marks)"
class MonthlyPerformanceIssue(models.Model):
    class Status(models.TextChoices):
        DRAFT = 'DRAFT', 'Draft'
        ISSUED = 'ISSUED', 'Issued'
        CLOSED = 'CLOSED', 'Closed'
    scheme = models.ForeignKey(
        PerformanceScheme,
        on_delete=models.PROTECT,
        related_name='monthly_issues'
    )

    campus_department = models.ForeignKey(
        'departments.CampusDepartment',
        on_delete=models.PROTECT,
        related_name='performance_issues'
    )

    month = models.DateField()

    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.DRAFT
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='created_performance_issues'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-month']

        constraints = [ 
            models.UniqueConstraint(
                fields=['campus_department', 'month'],
                name='unique_monthly_performance_issue'
            ),
        ]
    def clean(self):
            errors = {}
    
            if self.scheme_id and self.campus_department_id:
    
                if self.scheme.status != PerformanceScheme.Status.ACTIVE:
                    errors["scheme"] = (
                        "Only an active performance scheme can be used."
                    )
    
                if self.scheme.department_id != self.campus_department.department_id:
                    errors["scheme"] = (
                        "The scheme must belong to the same department."
                    )
    
                if not self.campus_department.is_active:
                    errors["campus_department"] = (
                        "This campus department is inactive."
                    )
    
                if not self.campus_department.department.is_active:
                    errors["campus_department"] = (
                        "The department is inactive."
                    )
    
            if self.month and self.month.day != 1:
                errors["month"] = (
                    "The month must be represented by its first day."
                )
            if self.scheme_id and self.month:
                start_year = int(self.scheme.academic_year.split("-")[0])

                if self.month.month >= 4:
                    expected_start_year = self.month.year
                else:
                    expected_start_year = self.month.year - 1

                if start_year != expected_start_year:
                    errors["month"] = (
                        "The selected month does not belong "
                        "to the scheme's academic year."
                    )
            if errors:
                raise ValidationError(errors)
            
    def __str__(self):
        return (
            f"{self.campus_department} -"
            f"{self.month:%B %Y}"
        )
    
class IssuedParameter(models.Model):

    issue = models.ForeignKey(
        MonthlyPerformanceIssue,
        on_delete=models.CASCADE,
        related_name='issued_parameters'
    )

    parameter = models.ForeignKey(
        PerformanceParameter,
        on_delete=models.PROTECT,
        related_name='issued_parameters'
    )

    max_marks = models.DecimalField(
        max_digits=7,
        decimal_places=2
    )

    created_at = models.DateTimeField(auto_now_add=True)
   

    class Meta:
        ordering = ['id']

        constraints = [
            models.UniqueConstraint(
                fields=['issue', 'parameter'],
                name='unique_issued_parameter'
            ),
            models.CheckConstraint(
                condition=Q(max_marks__gt=0),
                name='issued_parameter_max_marks_positive'
            ),
        ]
    def clean(self):
        errors = {}

        if self.issue_id and self.parameter_id:

            if self.parameter.scheme_id != self.issue.scheme_id:
                errors["parameter"] = (
                    "This parameter does not belong "
                    "to the selected performance scheme."
                )

            if not self.parameter.is_active:
                errors["parameter"] = (
                    "This parameter is inactive."
                )

        if errors:
            raise ValidationError(errors)

    def __str__(self):
        return (
            f"{self.issue} - "
            f"{self.parameter.name}"
        )
class EmployeePerformance(models.Model):

    class Status(models.TextChoices):
        DRAFT = 'DRAFT', 'Draft'
        SUBMITTED = 'SUBMITTED', 'Submitted'
        APPROVED = 'APPROVED', 'Approved'
        REJECTED = 'REJECTED', 'Rejected'

    employee = models.ForeignKey(
        Employee,
        on_delete=models.PROTECT,
        related_name='performance_evaluations'
    )

    issue = models.ForeignKey(
        MonthlyPerformanceIssue,
        on_delete=models.PROTECT,
        related_name='employee_evaluations'
    )

    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.DRAFT
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='created_employee_evaluations'
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

        constraints = [
            models.UniqueConstraint(
                fields=['employee', 'issue'],
                name='unique_employee_performance_issue'
            ),
        ]
    def clean(self):
        errors = {}

        if self.employee_id and self.issue_id:
            if (
                self._state.adding
                and self.issue.status != MonthlyPerformanceIssue.Status.ISSUED
            ):
                errors["issue"] = (
                    "Employee evaluations can only be created "
                    "for an issued monthly performance."
                )
            if (
                self.employee.campus_department_id
                != self.issue.campus_department_id
            ):
                errors["employee"] = (
                    "This employee does not belong "
                    "to the selected campus department."
                )

        if errors:
            raise ValidationError(errors)
    def __str__(self):
        return (
            f"{self.employee.employee_id} - "
            f"{self.issue}"
        )
class EmployeePerformanceScore(models.Model):

    evaluation = models.ForeignKey(
        EmployeePerformance,
        on_delete=models.CASCADE,
        related_name='scores'
    )

    issued_parameter = models.ForeignKey(
        IssuedParameter,
        on_delete=models.PROTECT,
        related_name='employee_scores'
    )

    obtained_marks = models.DecimalField(
        max_digits=7,
        decimal_places=2,
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['issued_parameter__id']

        constraints = [
            models.UniqueConstraint(
                fields=['evaluation', 'issued_parameter'],
                name='unique_score_per_evaluation_parameter'
            ),
            models.CheckConstraint(
                condition=(
                    Q(obtained_marks__isnull=True) |
                    Q(obtained_marks__gte=0)
                ),
                name='obtained_marks_non_negative'
            ),
        ]

    def __str__(self):
        return (
            f"{self.evaluation.employee.employee_id} - "
            f"{self.issued_parameter.parameter.name}"
        )
    def clean(self):
        errors = {}

        if self.evaluation_id and self.issued_parameter_id:

            if (
                self.evaluation.issue_id
                != self.issued_parameter.issue_id
            ):
                errors["issued_parameter"] = (
                    "This parameter does not belong "
                    "to this employee's monthly evaluation."
                )

            if (
                self.obtained_marks is not None
                and self.obtained_marks > self.issued_parameter.max_marks
            ):
                errors["obtained_marks"] = (
                    "Obtained marks cannot exceed maximum marks."
                )

        if (
            self.obtained_marks is not None
            and self.obtained_marks < 0
        ):
            errors["obtained_marks"] = (
                "Obtained marks cannot be negative."
            )

        if errors:
            raise ValidationError(errors)
class EmployeePerformanceRejection(models.Model):
    evaluation = models.ForeignKey(
        EmployeePerformance,
        on_delete=models.PROTECT,
        related_name="rejections"
    )
    reason = models.TextField()
    rejected_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="performance_rejections"
    )
    rejected_at = models.DateTimeField(
        auto_now_add=True
    )
    class Meta:
        ordering = ["-rejected_at"]

    def __str__(self):
        return f"Rejection - Evaluation {self.evaluation_id}"