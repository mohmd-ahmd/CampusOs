
from django.db import models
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

    scheme = models.ForeignKey(
        PerformanceScheme,
        on_delete=models.CASCADE,
        related_name='parameters'
    )

    name = models.CharField(max_length=150)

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
