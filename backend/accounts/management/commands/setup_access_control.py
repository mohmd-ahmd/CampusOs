from django.core.management.base import BaseCommand
from accounts.models import Permission, Role, RolePermission

class Command(BaseCommand):
    help = 'Create Default CampusOs Permissions and System roles'

    def handle(self, *args, **options):
        permissions = [
            ("employees.view", "View Employees", "Employees"),
            ("employees.add", "Add Employees", "Employees"),    
            ('employees.edit', "Edit Employees", "Employees"),
            ('employees.delete', "Delete Employees", "Employees"),
            ("salaries.view", "View Salaries", "Salaries"),
            ("performance.view", "View Performance", "Performance"),
        ]

        for code, name, module in permissions:
            Permission.objects.update_or_create(
                code=code,
                defaults={"name": name, "module": module}
            )
        system_roles = [
            ("MAIN_HR", "Main HR"),
            ("SUB_HR", "Sub-HR"),
            ("CEO", "CEO"),
            ("ZONE_HEAD", "Zone Head"),
            ("CAMPUS_HR", "Campus HR"),
        ] 

        for code, name in system_roles:
            Role.objects.update_or_create(
                code=code,
                defaults={"name": name, "is_system_role": True}
            )
        self.stdout.write(self.style.SUCCESS('CampusOs default permissions and roles created successfully.'))