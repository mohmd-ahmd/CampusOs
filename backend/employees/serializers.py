
from rest_framework import serializers

from .models import Employee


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
