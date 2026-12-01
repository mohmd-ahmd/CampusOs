from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import(
    User, 
    Permission,
    Role,
    RolePermission,
    UserAccessAssignment,
    UserAccessAssignmentPermissions,
)

@admin.register(User)
class CustomUserAdmin(UserAdmin):
    ordering = ("email",)
    list_display = ("email", "is_staff", "is_active", 'is_superuser')
    search_fields = ("email",)

    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Permissions", {
            'fields':
            (
                'is_active',
                'is_staff',
                'is_superuser',
                'groups',
                'user_permissions',
            )
        }),
        ('important dates', {
            'fields': ('last_login', 'date_joined')
        }),
    )

    add_fieldsets = (
        (None, {
            "classes": ("wide",),
            "fields": ("email", "password1", "password2"),
        }),
    )
@admin.register(Permission)
class PermissionAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "module")
    search_fields = ("code", "name", "module")
    list_filter = ("module",)
@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "is_system_role")
    search_fields = ("code", "name")
    list_filter = ("is_system_role",)
@admin.register(RolePermission)
class RolePermissionAdmin(admin.ModelAdmin):
    list_display = ("role", "permission", "effect")
    search_fields = ("role__name", "permission__name")
    list_filter = ("effect", 'role')   
@admin.register(UserAccessAssignment)
class UserAccessAssignmentAdmin(admin.ModelAdmin):
    list_display = ("user", "role", "scope_type", "organization", "zone", "campus", "is_active")
    search_fields = ("user__email", "role__name")
    list_filter = ("scope_type", 'role', 'is_active') 

@admin.register(UserAccessAssignmentPermissions)
class UserAccessAssignmentPermissionsAdmin(admin.ModelAdmin):

    list_display = (
        "assignment",
        "permission",
        "effect",
        "created_at",
    )

    search_fields = (
        "assignment__user__email",
        "permission__code",
        "permission__name",
    )

    list_filter = (
        "effect",
        "permission__module",
    )

    readonly_fields = ("created_at",)

# Register your models here.
