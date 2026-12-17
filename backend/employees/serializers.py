
from rest_framework import serializers
import re
from django.utils import timezone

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
    def validate_phone(self, value):
        value = value.strip()
        pattern = r"^(03\d{9}|\+923\d{9})$"
        if not re.fullmatch(pattern, value):
            raise serializers.ValidationError(
                "Enter a valid Pakistani phone number. "
                "Use 03001234567 or +923001234567."
            )
        return value
    def validate_date_joined(self, value):
        if value > timezone.localdate():
            raise serializers.ValidationError(
                "Joining date cannot be in the future."
            )
        return value
    def validate_date_of_confirmation(self, value):
        if value is None:
            return value

        if value > timezone.localdate():
            raise serializers.ValidationError(
                "Confirmation date cannot be in the future."
            )

        return value


    def validate(self, attrs):
        date_joined = attrs.get(
            "date_joined",
            self.instance.date_joined if self.instance else None
        )

        confirmation_date = attrs.get(
            "date_of_confirmation",
            self.instance.date_of_confirmation if self.instance else None
        )

        if date_joined and confirmation_date:
            if confirmation_date < date_joined:
                raise serializers.ValidationError({
                    "date_of_confirmation":
                        "Confirmation date cannot be earlier than joining date."
                })

        return attrs
    def validate_photo(self, value):
        if value and value.size > 5 * 1024 * 1024:
            raise serializers.ValidationError(
                "Photo size cannot exceed 5 MB."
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
