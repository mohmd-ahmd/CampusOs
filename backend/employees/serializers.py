from rest_framework import serializers
from .models import Employee

class EmployeeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Employee
        fields = '__all__'

        read_only_fields = ['id','created_at', 'updated_at']
        def validate_campus_department(self, value):
            if not value:
                raise serializers.ValidationError("This Department is not active at the selected campus")
            return value