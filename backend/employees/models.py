from django.db import models
from departments.models import CampusDepartment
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

    camppus_department = models.ForeignKey(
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

    class meta:
        ordering = ['full_name']

    def __str__ (self):
        return f"{self.employee_id} - {self.full_name}"
# Create your models here.
