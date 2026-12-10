from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError
from organizations.models import Organization, Zone, Campus
from departments.models import CampusDepartment

class CustomUserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("The Email field must be set")
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user
    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)

        if extra_fields.get('is_staff') is not True:
            raise ValueError('Superuser must have is_staff=True.')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Superuser must have is_superuser=True.')

        return self.create_user(email, password, **extra_fields)
class User(AbstractUser):
    username = None
    email  = models.EmailField(
        unique=True,
        verbose_name="Email Address"
    )
    is_main_hr = models.BooleanField(
        default=False,
        verbose_name="Main HR Account"
    )

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = []    

    objects = CustomUserManager()
    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["is_main_hr"],
                condition=models.Q(is_main_hr=True),
                name="only_one_main_hr_account"
            )
        ]

    def __str__(self):
        return self.email
class Permission(models.Model):
    code = models.CharField(
        max_length=100,
        unique=True,
        verbose_name="Permission Code"
    )
    name = models.CharField(
        max_length=150,
        verbose_name="Permission Name"
    )
    module = models.CharField(
        max_length=100,
        verbose_name="Module"
    )
    description = models.TextField(blank=True)
    class Meta:
        ordering = ["module", "name"]
    def __str__(self):
        return self.name

class Role(models.Model):
     code = models.CharField(
        max_length=50,
        unique=True,
        verbose_name="Role Code"
        )
     name = models.CharField(
        max_length=100,
        verbose_name="Role Name"
        )
     description = models.TextField(blank=True)
     is_system_role = models.BooleanField(default=False)
     created_at = models.DateTimeField(auto_now_add=True)
     permissions = models.ManyToManyField(
        Permission,
        through='RolePermission',
        related_name='roles'
    )
     
     class Meta:
        ordering = ['name']
     def __str__(self):
            return self.name
class RolePermission(models.Model):
    class Effects(models.TextChoices):
        ALLOW = 'ALLOW', 'Allow'
        DENY = 'DENY', 'Deny'
    role = models.ForeignKey(
        Role, 
        on_delete=models.CASCADE,
        related_name='role_permissions'
    )    
    permission = models.ForeignKey(
        Permission, 
        on_delete=models.CASCADE,
        related_name='role_permissions'
    )
    effect = models.CharField(
        max_length=10,
        choices=Effects.choices,
        default=Effects.ALLOW
    )
    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['role', 'permission'], 
                name='unique_permission_per_role'
            )
        ]
    def __str__(self):
        return f"{self.role.name} - {self.permission.name} ({self.effect})"
class UserAccessAssignment(models.Model):
    class ScopeType(models.TextChoices):
        TRUST = 'TRUST', 'Trust-wide'
        ZONE = 'ZONE', 'Zone-specific'
        CAMPUS = 'CAMPUS', 'Campus-specific'
        DEPARTMENT = 'DEPARTMENT', 'Department-specific'
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='access_assignments'
    )
    scope_type = models.CharField(
        max_length=10,
        choices=ScopeType.choices,
    )

    organization = models.ForeignKey(
        Organization,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='user_access_assignments'
    )
    zone = models.ForeignKey(
        Zone,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='user_access_assignments'
    )
    campus = models.ForeignKey(
        Campus,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='user_access_assignments'
    )
    campus_department = models.ForeignKey(
        CampusDepartment,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='user_access_assignments'
    )
    is_active = models.BooleanField(default=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_access_assignments'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ["user"]

        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(
                        scope_type="TRUST",
                        organization__isnull=False,
                        zone__isnull=True,
                        campus__isnull=True,
                        campus_department__isnull=True
                    )
                    |
                    models.Q(
                        scope_type="ZONE",
                        organization__isnull=True,
                        zone__isnull=False,
                        campus__isnull=True,
                        campus_department__isnull=True

                    )
                    |
                    models.Q(
                        scope_type="CAMPUS",
                        organization__isnull=True,
                        zone__isnull=True,
                        campus__isnull=False,
                        campus_department__isnull=True
                    )
                    |
                    models.Q(
                        scope_type="DEPARTMENT",
                        organization__isnull=True,
                        zone__isnull=True,
                        campus__isnull=True,
                        campus_department__isnull=False
                    )
                ),
                name="valid_user_access_scope"
            ),
            models.UniqueConstraint(
                fields=[
                    "user",
                    "scope_type",
                    "organization",
                    "zone",
                    "campus",
                    "campus_department"
                ],
                nulls_distinct=False,
                name="unique_user_role_scope"
            )
        ]
    def clean(self):
            if self.scope_type == self.ScopeType.TRUST:
                if (
                    not self.organization_id
                    or self.zone_id
                    or self.campus_id
                    or self.campus_department_id
                ):
                    raise ValidationError(
                        "Trust-wide access requires an organization only."
                    )

            elif self.scope_type == self.ScopeType.ZONE:
                if (
                    not self.zone_id
                    or self.organization_id
                    or self.campus_id
                    or self.campus_department_id
                ):
                    raise ValidationError(
                        "Zone access requires a zone only."
                    )

            elif self.scope_type == self.ScopeType.CAMPUS:
                if (
                    not self.campus_id
                    or self.organization_id
                    or self.zone_id
                    or self.campus_department_id
                ):
                    raise ValidationError(
                        "Campus access requires a campus only."
                    )

            elif self.scope_type == self.ScopeType.DEPARTMENT:
                if (
                    not self.campus_department_id
                    or self.organization_id
                    or self.zone_id
                    or self.campus_id
                ):
                    raise ValidationError(
                        "Department access requires a campus department only."
                    )
    def __str__(self):
        return f"{self.user.email} - ({self.scope_type})"
class UserAccessAssignmentPermissions(models.Model):
    class Effects(models.TextChoices):
        ALLOW = 'ALLOW', 'Allow'
        DENY = 'DENY', 'Deny'

    assignment = models.ForeignKey(
        UserAccessAssignment,
        on_delete=models.CASCADE,
        related_name='permission_overrides'
    )
    permission = models.ForeignKey(
        Permission,
        on_delete=models.PROTECT,
        related_name='user_assignment_permissions'
    )

    effect = models.CharField(
        max_length=10,
        choices=Effects.choices,
        default=Effects.ALLOW
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['assignment', 'permission'],
                name='unique_permission_per_assignment'
            )
        ]
    def __str__(self):
        return f"{self.assignment.user.email} - {self.permission.name} ({self.effect})"