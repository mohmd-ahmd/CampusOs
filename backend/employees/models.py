from django.db import models
from departments.models import CampusDepartment
from django.conf import settings

class Employee(models.Model):
    employee_id = models.CharField(
        max_length=30,
        unique=True
    )
    full_name = models.CharField(max_length=150)
    father_name = models.CharField(max_length=150)
    gender = models.CharField(max_length=10, choices=[('male', 'Male'), ('female', 'Female'),])
    phone = models.CharField(max_length=20)
    designation = models.CharField(max_length=150)
    date_joined = models.DateField()
    date_of_confirmation = models.DateField(
        null=True,
        blank=True
    )

    campus_department = models.ForeignKey(
        CampusDepartment, 
        on_delete=models.PROTECT, 
        related_name='employees'
    )

    employee_status = models.CharField(
        max_length=20,
        choices=[
            ('active','Active'),
            ('inactive', 'Inactive'),
            ('resigned', 'Resigned'),
            ('terminated', 'Terminated'),
        ],
        default='active'
    )
    photo = models.ImageField(
        upload_to='employees/',
        blank=True,
        null=True
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['full_name']
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(date_of_confirmation__isnull=True) |  
                    models.Q(date_of_confirmation__gte=models.F('date_joined'))
                ),
                name='confirmation_date_after_joining',
            )
        ]

    def __str__(self):
        return f"{self.employee_id} - {self.full_name}"
class EmployeeTransferHistory(models.Model):
    employee = models.ForeignKey(
        Employee,
        on_delete=models.PROTECT,
        related_name='transfer_history'
    )

    from_department = models.ForeignKey(
        CampusDepartment,
        on_delete=models.PROTECT,
        related_name='transfers_from'
    )

    to_department = models.ForeignKey(
        CampusDepartment,
        on_delete=models.PROTECT,
        related_name='transfers_to'
    )

    transfer_date = models.DateField()

    transferred_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='employee_transfers'
    )

    remarks = models.TextField(blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-transfer_date', '-created_at']
        constraints = [
            models.CheckConstraint(
                condition=~models.Q(from_department=models.F('to_department')),
                name='transfer_departments_must_differ',
            )
        ]

    def __str__(self):
        return (
            f"{self.employee.employee_id}: "
            f"{self.from_department} -> {self.to_department}"
        )
