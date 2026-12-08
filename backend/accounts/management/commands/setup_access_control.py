from django.core.management.base import BaseCommand
from accounts.models import Permission


class Command(BaseCommand):
    help = "Create or update CampusOS individual permissions"

    def handle(self, *args, **options):

        permissions = [

            # Dashboard
            ("dashboard.view", "View Dashboard", "Dashboard"),

            # Employees
            ("employees.view", "View Employees", "Employees"),
            ("employees.add", "Add Employees", "Employees"),
            ("employees.edit", "Edit Employees", "Employees"),
            ("employees.delete", "Delete Employees", "Employees"),
            ("employees.export", "Export Employees", "Employees"),
            ("employees.transfer", "Transfer Employees","Employees"),

            # Organizations
            ("organizations.view", "View Organizations", "Organizations"),
            ("organizations.add", "Add Organizations", "Organizations"),
            ("organizations.edit", "Edit Organizations", "Organizations"),
            ("organizations.delete", "Delete Organizations", "Organizations"),

            # Departments
            ("departments.view", "View Departments", "Departments"),
            ("departments.add", "Add Departments", "Departments"),
            ("departments.edit", "Edit Departments", "Departments"),
            ("departments.delete", "Delete Departments", "Departments"),

            # Users
            ("users.view", "View Users", "Users"),
            ("users.add", "Create Users", "Users"),
            ("users.edit", "Edit Users", "Users"),
            ("users.delete", "Delete Users", "Users"),

            # Legacy role permissions (retained temporarily)
            ("roles.view", "View Roles", "Roles"),
            ("roles.add", "Create Roles", "Roles"),
            ("roles.edit", "Edit Roles", "Roles"),
            ("roles.delete", "Delete Roles", "Roles"),

            # Access Management
            ("access.assign", "Assign User Access", "Access"),
            ("access.manage_permissions", "Manage User Permissions", "Access"),

            # Performance
            ("performance.view", "View Performance", "Performance"),
            ("performance.add", "Create Performance Records", "Performance"),
            ("performance.edit", "Edit Performance Records", "Performance"),
            ("performance.delete", "Delete Performance Records", "Performance"),
            ("performance.enter_marks", "Enter Performance Marks", "Performance"),
            ("performance.approve", "Approve Performance", "Performance"),
            ("performance.export", "Export Performance Reports", "Performance"),

            # Appraisal
            ("appraisal.view", "View Appraisals", "Appraisal"),
            ("appraisal.manage", "Manage Appraisal Cycles", "Appraisal"),
            ("appraisal.approve", "Approve Appraisals", "Appraisal"),
            ("appraisal.export", "Export Appraisal Reports", "Appraisal"),

            # Salary
            ("salary.view", "View Salary", "Salary"),
            ("salary.adjust", "Manage Salary Adjustments", "Salary"),
            ("salary.export", "Export Salary Reports", "Salary"),

            # Reports
            ("reports.view", "View Reports", "Reports"),
            ("reports.export", "Export Reports", "Reports"),
        ]

        created_count = 0
        updated_count = 0

        for code, name, module in permissions:

            permission, created = Permission.objects.update_or_create(
                code=code,
                defaults={
                    "name": name,
                    "module": module,
                }
            )

            if created:
                created_count += 1
            else:
                updated_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Permission setup completed. "
                f"Created: {created_count}, Updated: {updated_count}"
            )
        )