
from rest_framework import serializers

from django.db import transaction
from .models import (
    PerformanceScheme, PerformanceParameter, MonthlyPerformanceIssue,
    EmployeePerformance, EmployeePerformanceScore, EmployeePerformanceRejection
)
from .services import issue_monthly_performance
from django.core.exceptions import ValidationError as DjangoValidationError
class PerformanceParameterSerializer(serializers.ModelSerializer):

    class Meta:
        model = PerformanceParameter
        fields = [
            'id',
            'name',
            'parameter_type',
            'description',
            'max_marks',
            'display_order',
            'is_active',
        ]
        read_only_fields = ['id']

    def validate_max_marks(self, value):
        if value <= 0:
            raise serializers.ValidationError(
                "Maximum marks must be greater than zero."
            )
        return value


class PerformanceSchemeSerializer(serializers.ModelSerializer):

    department_name = serializers.CharField(
        source='department.name',
        read_only=True
    )

    parameters = PerformanceParameterSerializer(many=True)

    class Meta:
        model = PerformanceScheme
        fields = [
            'id',
            'department',
            'department_name',
            'academic_year',
            'version',
            'status',
            'parameters',
            'created_by',
            'created_at',
        ]
        read_only_fields = [
            'id',
            'version',
            'status',
            'created_by',
            'created_at',
        ]

    def validate_department(self, value):
        if not value.is_active:
            raise serializers.ValidationError(
                "Cannot use an inactive department."
            )
        return value

    def validate_academic_year(self, value):
        import re

        if not re.fullmatch(r'\d{4}-\d{4}', value):
            raise serializers.ValidationError(
                "Enter academic year in YYYY-YYYY format."
            )

        start_year, end_year = map(int, value.split('-'))

        if end_year != start_year + 1:
            raise serializers.ValidationError(
                "Academic year must contain two consecutive years."
            )

        return value
    
    def validate_parameters(self, value):
        if not value:
            raise serializers.ValidationError(
                "A performance scheme must have at least one parameter."
            )

        names = [item['name'].strip().lower() for item in value]

        if len(names) != len(set(names)):
            raise serializers.ValidationError(
                "Parameter names must be unique within a scheme."
            )

        for item in value:
            item['name'] = item['name'].strip()

        return value

    @transaction.atomic
    def create(self, validated_data):

        parameters_data = validated_data.pop('parameters')

        scheme = PerformanceScheme.objects.create(
            created_by=self.context['request'].user,
            **validated_data
        )

        PerformanceParameter.objects.bulk_create([
            PerformanceParameter(
                scheme=scheme,
                **parameter_data
            )
            for parameter_data in parameters_data
        ])

        return scheme

    def update(self, instance, validated_data):
        if instance.status != PerformanceScheme.Status.DRAFT:
            raise serializers.ValidationError(
                "Only draft schemes can be edited. "
                "Create a new version instead."
            )

        parameters_data = validated_data.pop('parameters', None)

        # Do not allow changing the department or academic year.
        validated_data.pop('department', None)
        validated_data.pop('academic_year', None)

        for attr, value in validated_data.items():
            setattr(instance, attr, value)

        instance.save()

        if parameters_data is not None:
            instance.parameters.all().delete()

            PerformanceParameter.objects.bulk_create([
                PerformanceParameter(
                    scheme=instance,
                    **parameter_data
                )
                for parameter_data in parameters_data
            ])

        return instance
class MonthlyPerformanceIssueSerializer(serializers.ModelSerializer):

    optional_parameter_ids = serializers.ListField(
        child=serializers.IntegerField(min_value=1),
        required=False,
        write_only=True,
        default=list
    )

    class Meta:
        model = MonthlyPerformanceIssue

        fields = [
            'id',
            'campus_department',
            'month',
            'optional_parameter_ids',
            'scheme',
            'status',
            'created_by',
            'created_at',
        ]

        read_only_fields = [
            'id',
            'scheme',
            'status',
            'created_by',
            'created_at',
        ]

    def create(self, validated_data):
        optional_parameter_ids = validated_data.pop(
            'optional_parameter_ids', []
        )

        try:
            return issue_monthly_performance(
                campus_department=validated_data['campus_department'],
                month=validated_data['month'],
                created_by=self.context['request'].user,
                optional_parameter_ids=optional_parameter_ids
            )

        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.messages)
class EmployeePerformanceSerializer(serializers.ModelSerializer):
    class Meta:
        model = EmployeePerformance
        fields = [
            "id",
            "employee",
            "issue",
            "status",
            "created_by",
        ]

        read_only_fields = [
            "id",
            "status",
            "created_by",
        ]
        def create(self, validated_data):
            validated_data["created_by"] = self.context["request"].user
            instance = EmployeePerformance(**validated_data)

            try: 
                instance.full_clean()
            except DjangoValidationError as exc:
                raise serializers.ValidationError(exc.message_dict)
            instance.save()
            return instance
class EmployeePerformanceScoreSerializer(serializers.ModelSerializer):

    class Meta:
        model = EmployeePerformanceScore

        fields = [
            "id",
            "evaluation",
            "issued_parameter",
            "obtained_marks",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "created_at",
            "updated_at",
        ]

    def validate(self, attrs):

        evaluation = attrs.get(
            "evaluation",
            self.instance.evaluation if self.instance else None
        )

        if evaluation and evaluation.status != EmployeePerformance.Status.DRAFT:
            raise serializers.ValidationError(
                "Marks can only be modified for draft evaluations."
            )

        if "obtained_marks" not in attrs and not self.instance:
            raise serializers.ValidationError({
                "obtained_marks": "This field is required."
            })

        if self.instance:
            instance = self.instance

            for attr, value in attrs.items():
                setattr(instance, attr, value)
        else:
            instance = EmployeePerformanceScore(**attrs)

        try:
            instance.full_clean()
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.message_dict)

        return attrs
class EmployeePerformanceRejectionSerializer(
    serializers.ModelSerializer
):
    rejected_by_email = serializers.EmailField(
        source="rejected_by.email",
        read_only=True
    )

    class Meta:
        model = EmployeePerformanceRejection
        fields = [
            "id",
            "reason",
            "rejected_by",
            "rejected_by_email",
            "rejected_at",
        ]


class EmployeePerformanceDetailSerializer(
    serializers.ModelSerializer
):
    employee_name = serializers.CharField(
        source="employee.full_name",
        read_only=True
    )

    employee_code = serializers.CharField(
        source="employee.employee_id",
        read_only=True
    )

    month = serializers.DateField(
        source="issue.month",
        read_only=True
    )

    scores = EmployeePerformanceScoreSerializer(
        many=True,
        read_only=True
    )

    rejections = EmployeePerformanceRejectionSerializer(
        many=True,
        read_only=True
    )

    class Meta:
        model = EmployeePerformance
        fields = [
            "id",
            "employee",
            "employee_name",
            "employee_code",
            "issue",
            "month",
            "status",
            "scores",
            "rejections",
            "created_by",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields