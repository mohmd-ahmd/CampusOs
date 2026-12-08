
from rest_framework import serializers

from .models import Employee, EmployeeTransferHistory

class EmployeeSerializer(serializers.ModelSerializer):

    class Meta:
        model = Employee
        fields = '__all__'

        read_only_fields = [
            'id',
            'created_at',
            'updated_at',
        ]

    def validate_campus_department(self, value):

        # Check whether this department is active globally.
        if not value.department.is_active:
            raise serializers.ValidationError(
                "This department is currently inactive."
            )

        # Check whether this department is active at this campus.
        if not value.is_active:
            raise serializers.ValidationError(
                "This department is not active at the selected campus."
            )

        return value

class EmployeeTransferHistorySerializer(serializers.ModelSerializer):
    employee_id = serializers.CharField(
        source='employee.employee_id',
        read_only=True
    )

    employee_name = serializers.CharField(
        source='employee.full_name',
        read_only=True
    )

    from_department_name = serializers.StringRelatedField(
        source='from_department',
        read_only=True
    )

    to_department_name = serializers.StringRelatedField(
        source='to_department',
        read_only=True
    )

    transferred_by_email = serializers.EmailField(
        source='transferred_by.email',
        read_only=True
    )

    class Meta:
        model = EmployeeTransferHistory
        fields = [
            'id',
            'employee',
            'employee_id',
            'employee_name',
            'from_department',
            'from_department_name',
            'to_department',
            'to_department_name',
            'transfer_date',
            'transferred_by',
            'transferred_by_email',
            'remarks',
            'created_at',
        ]
